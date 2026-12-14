from __future__ import annotations

import ctypes
import subprocess
import threading
import time

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


class PowerManager:
    def __init__(self):
        self._stop = threading.Event()
        self._thread = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._keep_awake, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _keep_awake(self) -> None:
        if not hasattr(ctypes, "windll"):
            return
        try:
            while not self._stop.is_set():
                ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
                self._stop.wait(30)
        finally:
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)


from domain.models import BLOCKING_STATUSES


def can_shutdown(db) -> bool:
    placeholders = ",".join("?" for _ in BLOCKING_STATUSES)
    return db.connection.execute(
        f"SELECT 1 FROM sessions WHERE status IN ({placeholders}) LIMIT 1",
        BLOCKING_STATUSES,
    ).fetchone() is None


def shutdown_countdown(db, *, seconds: int = 30, cancel_event=None, shutdown: bool = False,
                       sleep=time.sleep, execute=subprocess.run) -> bool:
    if not can_shutdown(db):
        return False
    for remaining in range(seconds, 0, -1):
        if cancel_event is not None and cancel_event.is_set():
            return False
        if not can_shutdown(db):
            return False
        sleep(1)
    if shutdown:
        execute(["shutdown", "/s", "/t", "0"], check=False, capture_output=True)
    return True


def run_shutdown_countdown(db_path, **kwargs) -> bool:
    """Thread entry point: SQLite connections are thread-bound, so open a dedicated one and close it."""
    from system.database import Database

    db = Database(db_path)
    try:
        return shutdown_countdown(db, **kwargs)
    finally:
        db.close()
