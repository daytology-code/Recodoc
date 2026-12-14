"""NAS/SMB 등 불안정한 경로를 위한 안전한 파일시스템 접근 헬퍼."""
from __future__ import annotations

import logging
from pathlib import Path

_LOG = logging.getLogger(__name__)


def _mtime_or_none(path: Path) -> float | None:
    try:
        return path.stat().st_mtime
    except OSError as exc:
        _LOG.warning("stat 실패(건너뜀): %s (%s)", path, exc)
        return None


def list_session_metadata(out_root: str | Path) -> list[Path]:
    """Return metadata.json files under out_root, newest first; skips unreadable entries."""
    root = Path(out_root)
    try:
        if not root.is_dir():
            return []
        candidates = list(root.rglob("metadata.json"))
    except OSError as exc:
        _LOG.warning("세션 목록 탐색 실패: %s (%s)", root, exc)
        return []
    stamped = [(m, p) for p in candidates if (m := _mtime_or_none(p)) is not None]
    stamped.sort(key=lambda item: item[0], reverse=True)
    return [p for _, p in stamped]


def read_text_safe(path: str | Path, missing: str) -> str:
    """Read UTF-8 text; returns `missing` if absent and a Korean error note on OS/decoding failure."""
    p = Path(path)
    try:
        if not p.is_file():
            return missing
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return "(파일 인코딩 오류로 내용을 표시할 수 없습니다)"
    except OSError as exc:
        _LOG.warning("파일 읽기 실패: %s (%s)", p, exc)
        return "(파일을 읽을 수 없습니다 — 네트워크 저장소 연결을 확인하세요)"
