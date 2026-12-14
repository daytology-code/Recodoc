"""QThread 안전 종료 유틸 (창 종료 시 실행 중 워커 정리)."""
from __future__ import annotations

from PySide6.QtCore import QThread


def shutdown_qthread(thread: QThread | None, *, timeout_ms: int = 3000) -> None:
    """Request interruption, quit event loop, wait; terminate only as a last resort."""
    if thread is None:
        return
    try:
        if not thread.isRunning():
            return
        thread.requestInterruption()
        thread.quit()
        if not thread.wait(timeout_ms):
            thread.terminate()
            thread.wait(1000)
    except RuntimeError:
        # Underlying C++ object already deleted.
        pass
