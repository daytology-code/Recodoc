from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Any

from domain.models import BLOCKING_STATUSES, SessionStatus

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS sessions (
 session_id TEXT PRIMARY KEY, label TEXT NOT NULL, is_last_session INTEGER NOT NULL DEFAULT 0,
 shutdown_after INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'PENDING',
 start_time_kst TEXT, end_time_kst TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS segments (
 segment_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
 sequence INTEGER NOT NULL, start_frame INTEGER NOT NULL, end_frame INTEGER NOT NULL,
 wav_path TEXT, opus_path TEXT, status TEXT NOT NULL DEFAULT 'PENDING', sha256 TEXT,
 UNIQUE(session_id, sequence)
);
CREATE TABLE IF NOT EXISTS patient_markers (
 marker_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
 offset_seconds REAL NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stt_checkpoints (
 checkpoint_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
 start_seconds REAL NOT NULL, end_seconds REAL NOT NULL, text TEXT NOT NULL,
 UNIQUE(session_id, start_seconds, end_seconds)
);
CREATE TABLE IF NOT EXISTS tasks (
 task_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
 stage TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDING', retry_count INTEGER NOT NULL DEFAULT 0,
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, error TEXT,
 UNIQUE(session_id, stage)
);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
"""


def migrate_legacy_database(
    directory: str | Path,
    *,
    legacy_name: str = "record_med.sqlite3",
    new_name: str = "recodoc.sqlite3",
) -> Path | None:
    """Move a pre-rename Recodoc database (and WAL/SHM sidecars) to its new filename."""
    base = Path(directory)
    legacy = base / legacy_name
    target = base / new_name
    if not legacy.is_file() or target.exists():
        return None
    legacy.replace(target)
    for suffix in ("-wal", "-shm"):
        sidecar = base / f"{legacy_name}{suffix}"
        if sidecar.exists():
            sidecar.replace(base / f"{new_name}{suffix}")
    return target


class Database:
    def __init__(self, path: str | Path = "./work/recodoc.sqlite3") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path, timeout=30)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.execute("PRAGMA synchronous = FULL")
        self.connection.executescript(SCHEMA)
        self.connection.commit()

    def create_session(self, session_id: str, label: str, *, is_last_session: bool = False,
                       shutdown_after: bool = False, status: str = "PENDING",
                       start_time_kst: datetime | None = None) -> None:
        self.connection.execute(
            "INSERT INTO sessions(session_id,label,is_last_session,shutdown_after,status,start_time_kst) VALUES(?,?,?,?,?,?)",
            (session_id, label, int(is_last_session), int(shutdown_after), status,
             start_time_kst.isoformat() if start_time_kst else None),
        )
        self.connection.commit()

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        row = self.connection.execute(
            "SELECT * FROM sessions WHERE session_id=?", (session_id,)
        ).fetchone()
        return dict(row) if row is not None else None

    def update_session_status(
        self,
        session_id: str,
        status: SessionStatus | str,
        *,
        end_time_kst: datetime | None = None,
    ) -> None:
        value = SessionStatus(status).value
        if end_time_kst is not None:
            self.connection.execute(
                "UPDATE sessions SET status=?, end_time_kst=? WHERE session_id=?",
                (value, end_time_kst.isoformat(), session_id),
            )
        else:
            self.connection.execute(
                "UPDATE sessions SET status=? WHERE session_id=?",
                (value, session_id),
            )
        self.connection.commit()

    def get_incomplete_sessions(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT * FROM sessions WHERE status IN ('PENDING','FAILED','RECORDING','PROCESSING') ORDER BY start_time_kst, created_at"
        ).fetchall()
        return [dict(row) for row in rows]

    def get_checkpoints(self, session_id: str) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT * FROM stt_checkpoints WHERE session_id=? ORDER BY start_seconds", (session_id,)
        ).fetchall()
        return [dict(row) for row in rows]

    def has_blocking_tasks(self) -> bool:
        placeholders = ",".join("?" for _ in BLOCKING_STATUSES)
        return self.connection.execute(
            f"SELECT 1 FROM sessions WHERE status IN ({placeholders}) LIMIT 1",
            BLOCKING_STATUSES,
        ).fetchone() is not None

    def get_task_errors(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            """SELECT t.session_id, t.stage, t.status, t.retry_count, t.error, t.updated_at, s.status AS session_status
               FROM tasks t
               JOIN sessions s ON s.session_id = t.session_id
               WHERE (t.error IS NOT NULL AND t.error != '') OR t.status = 'FAILED'
               ORDER BY t.updated_at DESC"""
        ).fetchall()
        return [dict(row) for row in rows]

    def reset_session_for_retry(self, session_id: str) -> None:
        self.connection.execute(
            "UPDATE tasks SET status='PENDING', retry_count=0, error=NULL, updated_at=CURRENT_TIMESTAMP WHERE session_id=? AND status!='COMPLETE'",
            (session_id,),
        )
        self.connection.execute(
            "UPDATE sessions SET status='PENDING' WHERE session_id=?",
            (session_id,),
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()
