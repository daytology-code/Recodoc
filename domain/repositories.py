from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol

from .models import SessionStatus


class SessionRepository(Protocol):
    def create_session(
        self,
        session_id: str,
        label: str,
        *,
        is_last_session: bool = False,
        shutdown_after: bool = False,
        status: str = "PENDING",
        start_time_kst: datetime | None = None,
    ) -> None: ...

    def get_session(self, session_id: str) -> dict[str, Any] | None: ...

    def update_session_status(
        self,
        session_id: str,
        status: SessionStatus | str,
        *,
        end_time_kst: datetime | None = None,
    ) -> None: ...

    def get_incomplete_sessions(self) -> list[dict[str, Any]]: ...

    def has_blocking_tasks(self) -> bool: ...
