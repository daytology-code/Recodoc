from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Sequence


def detect_silence_intervals(
    checkpoints: Sequence[dict[str, Any]],
    *,
    min_gap_seconds: float = 120.0,
) -> list[tuple[float, float]]:
    """Detect long silent gaps between consecutive STT checkpoints for patient splitting."""
    ordered = sorted(checkpoints, key=lambda r: float(r["start_seconds"]))
    silences: list[tuple[float, float]] = []
    for prev, curr in zip(ordered, ordered[1:]):
        gap_start = float(prev["end_seconds"])
        gap_end = float(curr["start_seconds"])
        if gap_end - gap_start >= min_gap_seconds:
            silences.append((gap_start, gap_end))
    return silences


def _format_hms(seconds: float) -> str:
    total = max(0, int(seconds))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d}"


def _format_gap_duration(seconds: float) -> str:
    total = max(1, int(round(seconds)))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    parts: list[str] = []
    if hrs:
        parts.append(f"{hrs}시간")
    if mins:
        parts.append(f"{mins}분")
    if secs or not parts:
        parts.append(f"{secs}초")
    return " ".join(parts)


def _format_stamp(offset_seconds: float, session_start: datetime | None) -> str:
    elapsed = _format_hms(offset_seconds)
    if session_start is not None:
        wall = (session_start + timedelta(seconds=offset_seconds)).strftime("%H:%M:%S")
        return f"[{wall} | +{elapsed}]"
    return f"[+{elapsed}]"


def format_transcript_with_timestamps(
    checkpoints: Sequence[dict[str, Any]],
    *,
    interval_seconds: float = 300.0,
    gap_seconds: float = 15.0,
    session_start: datetime | None = None,
) -> str:
    """Insert initial, periodic, and post-silence paragraph-break timestamps into transcript text."""
    ordered = sorted(checkpoints, key=lambda r: float(r["start_seconds"]))
    lines: list[str] = []
    last_stamp_at: float | None = None
    prev_end: float | None = None

    for row in ordered:
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        start = float(row["start_seconds"])
        end = float(row["end_seconds"])
        gap = (start - prev_end) if prev_end is not None else 0.0

        if prev_end is not None and gap >= gap_seconds:
            # Blank-line paragraph break + resume timestamp header after silence
            lines.append("")
            lines.append(
                f"{_format_stamp(start, session_start)} (공백 {_format_gap_duration(gap)} 후 대화 시작)"
            )
            lines.append(text)
            last_stamp_at = start
        elif last_stamp_at is None or (start - last_stamp_at) >= interval_seconds:
            lines.append(f"{_format_stamp(start, session_start)} {text}")
            last_stamp_at = start
        else:
            lines.append(text)
        prev_end = max(prev_end or end, end)

    return "\n".join(lines)
