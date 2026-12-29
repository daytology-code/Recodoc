from __future__ import annotations

from datetime import datetime
import multiprocessing as mp
import os
from pathlib import Path
import queue
import subprocess
import threading

from ai.summary_worker import validate_ollama_endpoint
from domain.models import SessionStatus
from recording.recorder_proc import recorder_process
from storage.paths import validate_save_dir
from system.config import AppConfig, ScheduleConfig, save_config
from system.database import Database, migrate_legacy_database
from system.logger import attach_file_handler, configure_logger, mask_sensitive, migrate_legacy_log
from system.power_manager import can_shutdown
from system.scheduler import Scheduler
from tasks.pipeline import run_pipeline, unload_ollama

_LOG = configure_logger("recodoc.controller")


class Controller:
    def __init__(self, config: AppConfig, config_path="config.json", db_path=None):
        self.config, self.config_path = config, Path(config_path)
        work_dir = Path(config.local_work_dir)
        if db_path is None:
            migrate_legacy_database(work_dir)
            db_path = work_dir / "recodoc.sqlite3"
        db_resolved = Path(db_path)
        migrate_legacy_log(db_resolved.parent)
        self.db = Database(db_resolved)
        self.log_file_path = self.db.path.parent / "recodoc.log"
        attach_file_handler(_LOG, self.log_file_path)
        self.scheduler = Scheduler(config.schedule, config.timezone)
        self.process = None
        self.pipeline_process = None
        self.pipeline_stop_event = None
        self.command_queue = self.event_queue = None
        self.pipeline_event_queue = mp.Queue()
        self.session_id: str | None = None
        self.session_dirs: dict[str, Path] = {}
        self.recording_started_at: datetime | None = None
        self.marker_count: int = 0
        self._pipeline_queue: list[str] = []
        self._pipeline_session_id: str | None = None
        self._pipeline_paused: bool = False
        self._recover_pending_sessions()

    @property
    def recording(self) -> bool:
        return self.process is not None and self.process.is_alive()

    @property
    def processing(self) -> bool:
        return self.pipeline_process is not None and self.pipeline_process.is_alive()

    @property
    def recording_elapsed_seconds(self) -> int:
        if not self.recording or self.recording_started_at is None:
            return 0
        delta = datetime.now(self.scheduler.timezone) - self.recording_started_at
        return max(0, int(delta.total_seconds()))

    @property
    def current_segment_count(self) -> int:
        if not self.session_id:
            return 0
        session_dir = self.session_dirs.get(self.session_id)
        if not session_dir or not session_dir.is_dir():
            return 0
        return sum(1 for p in session_dir.glob("segment_*.wav"))

    @property
    def current_session_size_mb(self) -> float:
        if not self.session_id:
            return 0.0
        session_dir = self.session_dirs.get(self.session_id)
        if not session_dir or not session_dir.is_dir():
            return 0.0
        total = sum(p.stat().st_size for p in session_dir.glob("segment_*.wav") if p.is_file())
        return total / (1024 * 1024)

    def set_output_dir(self, path: str) -> None:
        resolved = validate_save_dir(path)
        self.config.output_save_dir = str(resolved)
        save_config(self.config, self.config_path)

    def set_ollama_model(self, model_name: str) -> None:
        cleaned = model_name.strip()
        if not cleaned:
            raise ValueError("모델 이름이 비어 있습니다.")
        self.config.ollama_model = cleaned
        save_config(self.config, self.config_path)
        _LOG.info("Active summary model updated: %s", cleaned)

    def set_summary_endpoint(self, endpoint: str) -> None:
        cleaned = validate_ollama_endpoint(endpoint)
        self.config.summary_endpoint = cleaned
        save_config(self.config, self.config_path)
        _LOG.info("Local summary endpoint updated: %s", cleaned)

    def open_output_dir(self, *, opener=None) -> Path:
        resolved = validate_save_dir(self.config.output_save_dir, create=True)
        if opener is not None:
            opener(str(resolved))
        elif hasattr(os, "startfile"):
            os.startfile(str(resolved))
        else:
            subprocess.Popen(["xdg-open", str(resolved)])
        return resolved

    def update_schedule(
        self,
        *,
        enabled: bool,
        am_start: str,
        am_end: str,
        pm_start: str,
        pm_end: str,
        lunch_pause: str | None = None,
        saturday_enabled: bool | None = None,
        saturday_am_start: str | None = None,
        saturday_am_end: str | None = None,
        sunday_enabled: bool | None = None,
    ) -> ScheduleConfig:
        cur = self.config.schedule
        validated = ScheduleConfig(
            enabled=enabled,
            am_start=am_start.strip(),
            am_end=am_end.strip(),
            pm_start=pm_start.strip(),
            pm_end=pm_end.strip(),
            lunch_pause=(cur.lunch_pause if lunch_pause is None else lunch_pause.strip()),
            saturday_enabled=(cur.saturday_enabled if saturday_enabled is None else saturday_enabled),
            saturday_am_start=(cur.saturday_am_start if saturday_am_start is None else saturday_am_start.strip()),
            saturday_am_end=(cur.saturday_am_end if saturday_am_end is None else saturday_am_end.strip()),
            sunday_enabled=(cur.sunday_enabled if sunday_enabled is None else sunday_enabled),
        )
        self.config.schedule = validated
        self.scheduler.config = validated
        save_config(self.config, self.config_path)
        return validated

    def should_trigger_shutdown(self, session_id: str) -> bool:
        row = self.db.get_session(session_id)
        if not row or not row.get("shutdown_after"):
            return False
        return can_shutdown(self.db)

    def start_recording(
        self,
        label: str = "MANUAL",
        *,
        is_last_session: bool = False,
        shutdown_after: bool = False,
        scheduled: bool = False,
    ) -> str:
        if self.recording and self.session_id:
            return self.session_id
        self._pipeline_paused = False
        self.interrupt_pipeline()
        if not scheduled:
            self.scheduler.manual_start(label)
        now = datetime.now(self.scheduler.timezone)
        self.session_id = f"{now:%Y%m%d_%H%M%S}_{label}"
        session_dir = Path(self.config.local_work_dir) / now.strftime("%Y/%m/%d") / f"session_{now:%H%M%S}_{label}"
        session_dir.mkdir(parents=True, exist_ok=True)
        self.session_dirs[self.session_id] = session_dir
        self.db.create_session(
            self.session_id,
            label,
            is_last_session=is_last_session,
            shutdown_after=shutdown_after,
            status=SessionStatus.RECORDING.value,
            start_time_kst=now,
        )
        self.command_queue, self.event_queue = mp.Queue(), mp.Queue()
        self.recording_started_at = now
        self.marker_count = 0
        self.process = mp.Process(
            target=recorder_process,
            args=(str(session_dir), self.command_queue, self.event_queue),
            kwargs={
                "device_name": self.config.microphone_name,
                "segment_seconds": int(self.config.segment_minutes) * 60,
                "session_id": self.session_id,
                "db_path": str(self.db.path),
            },
            name="recodoc-recorder",
        )
        self.process.start()
        _LOG.info("Recording started: session=%s scheduled=%s", self.session_id, scheduled)
        return self.session_id

    def stop_recording(self, *, scheduled: bool = False) -> None:
        if self.recording and self.command_queue is not None:
            if not scheduled:
                self.scheduler.manual_stop()
            self.command_queue.put({"action": "stop"})

    def extend_schedule(self, minutes: int = 15) -> None:
        self.scheduler.extend(minutes)

    def mark_patient(self) -> bool:
        if self.recording and self.command_queue is not None:
            self.command_queue.put({"action": "next_patient"})
            return True
        return False

    def poll_events(self) -> list[dict]:
        events: list[dict] = []
        for source in (self.event_queue, self.pipeline_event_queue):
            if source is None:
                continue
            while True:
                try:
                    event = source.get_nowait()
                except queue.Empty:
                    break
                events.append(event)
                etype = event.get("type")
                if etype == "patient_marked":
                    self.marker_count += 1
                elif etype == "stopped":
                    sid = event.get("session_id") or self.session_id
                    if sid:
                        self.db.update_session_status(
                            sid,
                            SessionStatus.PENDING,
                            end_time_kst=datetime.now(self.scheduler.timezone),
                        )
                        self._enqueue_pipeline(sid)
                elif etype in ("pipeline_complete", "pipeline_error", "pipeline_stopped"):
                    self._pipeline_session_id = None
                    if self.pipeline_process and not self.pipeline_process.is_alive():
                        self.pipeline_process.join(timeout=0)
                    self.pipeline_process = None
                    self._start_next_pipeline()
        if self.process is not None and not self.process.is_alive():
            self.process.join(timeout=0)
            exitcode = self.process.exitcode
            self.process = None
            self.recording_started_at = None
            if exitcode not in (0, None) and self.session_id:
                row = self.db.get_session(self.session_id)
                if row and row["status"] == SessionStatus.RECORDING.value:
                    self.db.update_session_status(self.session_id, SessionStatus.FAILED)
        self._start_next_pipeline()
        return events

    def _start_pipeline(self, session_id: str) -> None:
        if self.pipeline_process and self.pipeline_process.is_alive():
            return
        session_dir = self.session_dirs.get(session_id)
        if not session_dir or not Path(session_dir).is_dir():
            return
        self.pipeline_stop_event = mp.Event()
        self._pipeline_session_id = session_id
        self.pipeline_process = mp.Process(
            target=run_pipeline,
            args=(
                session_id,
                str(session_dir),
                str(self.db.path),
                self.config.output_save_dir,
                self.pipeline_event_queue,
                self.pipeline_stop_event,
            ),
            kwargs={
                "model_name": self.config.stt_model,
                "compute_type": self.config.stt_compute_type,
                "stt_initial_prompt": self.config.stt_initial_prompt,
                "ollama_model": self.config.ollama_model,
                "ollama_endpoint": self.config.summary_endpoint,
                "ai_summary_enabled": self.config.ai_summary_enabled,
                "transcript_gap_seconds": self.config.transcript_gap_seconds,
            },
            name=f"pipeline-{session_id}",
        )
        self.pipeline_process.start()

    def _enqueue_pipeline(self, session_id: str, *, front: bool = False) -> None:
        if session_id == self._pipeline_session_id or session_id in self._pipeline_queue:
            return
        if front:
            self._pipeline_queue.insert(0, session_id)
        else:
            self._pipeline_queue.append(session_id)
        self._start_next_pipeline()

    def pause_pipeline(self) -> None:
        """Pause background post-processing (e.g. at 13:50 before PM clinic) until next session completes."""
        self._pipeline_paused = True
        self.interrupt_pipeline()

    def retry_failed_sessions(self) -> list[str]:
        """Reset failed tasks/sessions to PENDING and enqueue them for immediate reprocessing."""
        errors = self.db.get_task_errors()
        session_ids = list(dict.fromkeys(row["session_id"] for row in errors))
        retried: list[str] = []
        self._pipeline_paused = False
        for sid in session_ids:
            row = self.db.get_session(sid)
            if not row:
                continue
            started = datetime.fromisoformat(row["start_time_kst"]) if row["start_time_kst"] else datetime.now(self.scheduler.timezone)
            session_dir = Path(self.config.local_work_dir) / started.strftime("%Y/%m/%d") / f"session_{started:%H%M%S}_{row['label']}"
            self.session_dirs[sid] = session_dir
            self.db.reset_session_for_retry(sid)
            if session_dir.is_dir():
                self._enqueue_pipeline(sid)
                retried.append(sid)
        _LOG.info("Retrying failed sessions: %s", retried)
        return retried

    def _start_next_pipeline(self) -> None:
        if self._pipeline_paused or self.recording or (self.pipeline_process and self.pipeline_process.is_alive()) or not self._pipeline_queue:
            return
        session_id = self._pipeline_queue.pop(0)
        self._start_pipeline(session_id)

    def _recover_pending_sessions(self) -> None:
        rows = self.db.get_incomplete_sessions()
        for row in rows:
            started = datetime.fromisoformat(row["start_time_kst"]) if row["start_time_kst"] else datetime.now(self.scheduler.timezone)
            label = row["label"]
            session_dir = Path(self.config.local_work_dir) / started.strftime("%Y/%m/%d") / f"session_{started:%H%M%S}_{label}"
            self.session_dirs[row["session_id"]] = session_dir
            if row["status"] == SessionStatus.RECORDING.value:
                self.db.update_session_status(row["session_id"], SessionStatus.PENDING)
            if row["status"] != SessionStatus.RECORDING.value or session_dir.exists():
                self._pipeline_queue.append(row["session_id"])
        self._start_next_pipeline()

    def interrupt_pipeline(self, *, join_timeout: float = 1.5) -> None:
        process = self.pipeline_process
        if not process:
            return
        interrupted_session = self._pipeline_session_id
        if not process.is_alive():
            self.pipeline_process = None
            self._pipeline_session_id = None
            if interrupted_session:
                row = self.db.get_session(interrupted_session)
                if row and row["status"] in ("PENDING", "FAILED", "PROCESSING"):
                    if interrupted_session not in self._pipeline_queue:
                        self._pipeline_queue.insert(0, interrupted_session)
            return
        if self.pipeline_stop_event:
            self.pipeline_stop_event.set()
        process.join(timeout=join_timeout)
        if process.is_alive():
            process.terminate()
            process.join(timeout=1.5)
            if process.is_alive():
                process.kill()
                process.join(timeout=1.0)
            # Offload Ollama unload HTTP request so GUI thread never blocks.
            threading.Thread(target=self._safe_unload_ollama, daemon=True).start()
            self.db.connection.execute("UPDATE sessions SET status='PENDING' WHERE status='PROCESSING'")
            self.db.connection.execute("UPDATE tasks SET status='PENDING',updated_at=CURRENT_TIMESTAMP WHERE status='RUNNING'")
            self.db.connection.commit()
        self._pipeline_session_id = None
        self.pipeline_process = None
        if interrupted_session and interrupted_session not in self._pipeline_queue:
            self._pipeline_queue.insert(0, interrupted_session)

    def _safe_unload_ollama(self) -> None:
        try:
            model = getattr(self.config, "ollama_model", None)
            endpoint = getattr(self.config, "summary_endpoint", None)
            if model and endpoint:
                unload_ollama(model=model, endpoint=endpoint)
            elif model:
                unload_ollama(model=model)
            elif endpoint:
                unload_ollama(endpoint=endpoint)
            else:
                unload_ollama()
        except Exception as exc:
            _LOG.warning("Local LLM unload failed: %s", mask_sensitive(exc))

    def close(self) -> None:
        self.stop_recording()
        if self.process:
            self.process.join(timeout=3)
        self.interrupt_pipeline(join_timeout=2.0)
        if self.pipeline_process:
            self.pipeline_process.join(timeout=2)
        self.db.close()
