from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class SessionStatus(StrEnum):
    RECORDING = "RECORDING"
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"


BLOCKING_STATUSES: tuple[str, ...] = (
    SessionStatus.RECORDING.value,
    SessionStatus.PENDING.value,
    SessionStatus.PROCESSING.value,
    SessionStatus.FAILED.value,
)

_ALLOWED_TRANSITIONS: dict[SessionStatus, set[SessionStatus]] = {
    SessionStatus.RECORDING: {SessionStatus.PENDING, SessionStatus.FAILED},
    SessionStatus.PENDING: {SessionStatus.PROCESSING, SessionStatus.FAILED, SessionStatus.PENDING},
    SessionStatus.PROCESSING: {SessionStatus.COMPLETE, SessionStatus.FAILED, SessionStatus.PENDING},
    SessionStatus.FAILED: {SessionStatus.PENDING, SessionStatus.PROCESSING},
    SessionStatus.COMPLETE: set(),
}


@dataclass
class Session:
    session_id: str
    label: str
    status: SessionStatus = SessionStatus.PENDING
    is_last_session: bool = False
    shutdown_after: bool = False
    start_time_kst: datetime | None = None
    end_time_kst: datetime | None = None

    def transition_to(self, next_status: SessionStatus | str) -> None:
        target = SessionStatus(next_status)
        if target not in _ALLOWED_TRANSITIONS[self.status]:
            raise ValueError(f"Invalid session state transition: {self.status.value} -> {target.value}")
        self.status = target

    @property
    def is_blocking(self) -> bool:
        return self.status.value in BLOCKING_STATUSES
