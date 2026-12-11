from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any


@dataclass
class ScheduleConfig:
    enabled: bool = False
    am_start: str = "09:00"
    am_end: str = "13:00"
    pm_start: str = "14:00"
    pm_end: str = "18:00"
    lunch_pause: str = "13:50"
    saturday_enabled: bool = True
    saturday_am_start: str = "09:00"
    saturday_am_end: str = "13:10"
    sunday_enabled: bool = False

    def __post_init__(self) -> None:
        for name in ("am_start", "am_end", "pm_start", "pm_end", "lunch_pause", "saturday_am_start", "saturday_am_end"):
            value = getattr(self, name)
            if name == "lunch_pause" and not value:
                continue
            _validate_hhmm(value, name)


@dataclass
class AppConfig:
    local_work_dir: str = "./work"
    output_save_dir: str = "./output"
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    microphone_name: str = ""
    timezone: str = "Asia/Seoul"
    ollama_model: str = "qwen2.5:7b-instruct-q4_K_M"
    segment_minutes: int = 30
    update_manifest_url: str = "https://daytology-code.github.io/Recodoc/latest.json"
    ai_summary_enabled: bool = False
    transcript_gap_seconds: float = 15.0

    def __post_init__(self) -> None:
        if self.segment_minutes <= 0:
            raise ValueError("segment_minutes must be positive")
        if self.transcript_gap_seconds <= 0:
            raise ValueError("transcript_gap_seconds must be positive")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppConfig":
        values = dict(data)
        values["schedule"] = ScheduleConfig(**values.get("schedule", {}))
        return cls(**values)


def _validate_hhmm(value: str, field_name: str) -> None:
    try:
        hour, minute = (int(part) for part in value.split(":"))
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"{field_name} must use HH:MM format") from exc
    if len(value) != 5 or not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"{field_name} must be a valid 24-hour HH:MM time")


def load_config(path: str | Path = "config.json") -> AppConfig:
    config_path = Path(path)
    if not config_path.exists():
        config = AppConfig()
        save_config(config, config_path)
        return config
    return AppConfig.from_dict(json.loads(config_path.read_text(encoding="utf-8")))


def save_config(config: AppConfig, path: str | Path = "config.json") -> None:
    config_path = Path(path)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(asdict(config), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
