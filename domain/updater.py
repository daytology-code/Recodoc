from __future__ import annotations

from dataclasses import dataclass

APP_VERSION = "1.2.8"


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    released_at: str
    download_url: str
    sha256: str
    notes: str = ""
    size_mb: float | None = None


def parse_version(version_str: str) -> tuple[int, ...]:
    cleaned = version_str.strip().lstrip("vV")
    parts: list[int] = []
    for token in cleaned.split("."):
        digits = "".join(ch for ch in token if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts) or (0,)


def is_newer_version(current: str, latest: str) -> bool:
    cur = parse_version(current)
    lat = parse_version(latest)
    max_len = max(len(cur), len(lat))
    cur_padded = cur + (0,) * (max_len - len(cur))
    lat_padded = lat + (0,) * (max_len - len(lat))
    return lat_padded > cur_padded


