from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Callable

from system.logger import mask_sensitive

STAGES = ("FINALIZE_AUDIO", "ENCODE_OPUS", "RUN_STT", "SUMMARIZE", "TRANSFER_OUTPUT", "VERIFY_OUTPUT", "CLEANUP_WAV")
BACKOFF_SECONDS = (10, 30, 60)


@dataclass
class TaskContext:
    session_id: str
    values: dict


class TaskManager:
    def __init__(self, db, handlers: dict[str, Callable[[TaskContext], object]], *, sleep=time.sleep, max_attempts: int = 3):
        self.db, self.handlers, self.sleep, self.max_attempts = db, handlers, sleep, max_attempts
        self.child_process = None
        self.ollama_unload: Callable[[], None] | None = None

    def run(self, session_id: str, context: TaskContext | None = None, *, stop_event=None) -> dict:
        context = context or TaskContext(session_id, {})
        self._set_session(session_id, "PROCESSING")
        try:
            for stage in STAGES:
                if stop_event is not None and stop_event.is_set():
                    self._set_session(session_id, "PENDING")
                    return context.values
                handler = self.handlers.get(stage)
                if handler is None:
                    continue
                self._set_task(session_id, stage, "RUNNING")
                for attempt in range(self.max_attempts):
                    try:
                        result = handler(context)
                        if stop_event is not None and stop_event.is_set():
                            self._set_task(session_id, stage, "PENDING")
                            self._set_session(session_id, "PENDING")
                            return context.values
                        if result is not None:
                            context.values[stage] = result
                        self._set_task(session_id, stage, "COMPLETE")
                        break
                    except Exception as exc:
                        safe_error = mask_sensitive(exc)
                        if stop_event is not None and stop_event.is_set():
                            self._set_task(session_id, stage, "PENDING", attempt, safe_error)
                            self._set_session(session_id, "PENDING")
                            return context.values
                        retry = attempt + 1
                        if retry >= self.max_attempts:
                            self._set_task(session_id, stage, "FAILED", retry, safe_error)
                            raise
                        self._set_task(session_id, stage, "PENDING", retry, safe_error)
                        self.sleep(BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)])
            self._set_session(session_id, "COMPLETE")
            return context.values
        except Exception:
            self._set_session(session_id, "FAILED")
            raise

    def interrupt_for_recording(self, session_id: str) -> None:
        if self.child_process is not None and self.child_process.is_alive():
            self.child_process.terminate()
            self.child_process.join(timeout=5)
            if self.child_process.is_alive():
                self.child_process.kill()
                self.child_process.join()
        if self.ollama_unload is not None:
            try:
                self.ollama_unload()
            finally:
                self.ollama_unload = None
        self._set_session(session_id, "PENDING")
        self.db.connection.execute("UPDATE tasks SET status='PENDING',updated_at=CURRENT_TIMESTAMP WHERE session_id=? AND status='RUNNING'", (session_id,))
        self.db.connection.commit()

    def _set_session(self, session_id: str, status: str) -> None:
        self.db.connection.execute("UPDATE sessions SET status=? WHERE session_id=?", (status, session_id))
        self.db.connection.commit()

    def _set_task(self, session_id: str, stage: str, status: str, retry: int = 0, error: str | None = None) -> None:
        self.db.connection.execute("""INSERT INTO tasks(session_id,stage,status,retry_count,error,updated_at)
            VALUES(?,?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(session_id,stage) DO UPDATE SET
            status=excluded.status,retry_count=MAX(tasks.retry_count,excluded.retry_count),error=excluded.error,updated_at=CURRENT_TIMESTAMP""",
            (session_id, stage, status, retry, error))
        self.db.connection.commit()


def run_pending_sessions(db, run_one: Callable[[str], object]) -> list[str]:
    completed = []
    for row in db.get_incomplete_sessions():
        if row["status"] == "RECORDING":
            continue
        run_one(row["session_id"])
        completed.append(row["session_id"])
    return completed
