from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PatientSegment:
    start_seconds: float
    end_seconds: float
    source: str


def split_patients(duration_seconds: float, *, markers: list[float] | None = None,
                   silence_intervals: list[tuple[float, float]] | None = None,
                   silence_threshold_seconds: float = 120,
                   bucket_seconds: int = 1800, overlap_seconds: int = 90) -> list[PatientSegment]:
    """Prefer user markers, then long silences, then overlapping half-hour buckets."""
    if duration_seconds <= 0:
        return []
    points = sorted({float(value) for value in (markers or []) if 0 < value < duration_seconds})
    source = "marker"
    if not points:
        points = sorted({(start + end) / 2 for start, end in (silence_intervals or [])
                         if end - start >= silence_threshold_seconds and 0 < (start + end) / 2 < duration_seconds})
        source = "silence"
    if points:
        boundaries = [0.0, *points, duration_seconds]
        return [PatientSegment(start, end, source) for start, end in zip(boundaries, boundaries[1:]) if end > start]
    segments = []
    start = 0.0
    while start < duration_seconds:
        end = min(duration_seconds, start + bucket_seconds)
        segments.append(PatientSegment(start, end, "fallback"))
        if end >= duration_seconds:
            break
        start = end - overlap_seconds
    return segments
