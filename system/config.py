from __future__ import annotations

from dataclasses import asdict, dataclass, field
import ipaddress
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

DEFAULT_STT_MODEL = "large-v3-turbo"
DEFAULT_STT_COMPUTE_TYPE = "float16"
DEFAULT_STT_INITIAL_PROMPT = (
    "한국어 진료 대화입니다. 주호소, 현병력, 이학적 검사, 처방, 재내원 등 "
    "의학 용어와 약품명을 정확히 기록하세요."
)
DEFAULT_OLLAMA_MODEL = "qwen3.5:4b"
DEFAULT_SUMMARY_ENDPOINT = "http://127.0.0.1:11434/api/generate"
_LOCAL_ENDPOINT_HOSTS = {"127.0.0.1", "localhost", "::1"}
# Tailscale assigns addresses from the RFC 6598 CGNAT range (100.64.0.0/10) and
# a dedicated IPv6 ULA prefix; MagicDNS names live under the ts.net suffix.
# Allowing only these keeps plain LAN/public hosts blocked while letting a
# clinician reach a model server on their own tailnet (WireGuard-encrypted).
_TAILSCALE_IPV4 = ipaddress.ip_network("100.64.0.0/10")
_TAILSCALE_IPV6 = ipaddress.ip_network("fd7a:115c:a1e0::/48")
_TAILSCALE_HOST_SUFFIX = ".ts.net"


def is_allowed_ai_host(host: str | None) -> bool:
    """True for loopback or Tailscale private hosts (no arbitrary remote hosts)."""
    cleaned = (host or "").strip().lower().rstrip(".")
    if not cleaned:
        return False
    if cleaned in _LOCAL_ENDPOINT_HOSTS:
        return True
    if cleaned.endswith(_TAILSCALE_HOST_SUFFIX) and len(cleaned) > len(_TAILSCALE_HOST_SUFFIX):
        return True
    try:
        address = ipaddress.ip_address(cleaned)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv4Address):
        return address in _TAILSCALE_IPV4
    return address in _TAILSCALE_IPV6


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
    ollama_model: str = DEFAULT_OLLAMA_MODEL
    summary_endpoint: str = DEFAULT_SUMMARY_ENDPOINT
    stt_model: str = DEFAULT_STT_MODEL
    stt_compute_type: str = DEFAULT_STT_COMPUTE_TYPE
    stt_initial_prompt: str = DEFAULT_STT_INITIAL_PROMPT
    segment_minutes: int = 30
    update_manifest_url: str = "https://daytology-code.github.io/Recodoc/latest.json"
    ai_summary_enabled: bool = False
    transcript_gap_seconds: float = 15.0

    def __post_init__(self) -> None:
        if self.segment_minutes <= 0:
            raise ValueError("segment_minutes must be positive")
        if self.transcript_gap_seconds <= 0:
            raise ValueError("transcript_gap_seconds must be positive")
        if not str(self.stt_model).strip():
            raise ValueError("stt_model must not be empty")
        _validate_local_endpoint(self.summary_endpoint)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppConfig":
        values = dict(data)
        values["schedule"] = ScheduleConfig(**values.get("schedule", {}))
        known = {f.name for f in cls.__dataclass_fields__.values()}
        values = {key: value for key, value in values.items() if key in known}
        return cls(**values)


def _validate_local_endpoint(endpoint: str) -> None:
    parsed = urlparse(str(endpoint).strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("summary_endpoint must use http or https")
    if not is_allowed_ai_host(parsed.hostname):
        raise ValueError("summary_endpoint must target localhost or a Tailscale private address")
    if parsed.username or parsed.password:
        raise ValueError("summary_endpoint must not contain credentials")
    _ = parsed.port  # raises ValueError on a malformed port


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
