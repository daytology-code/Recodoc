from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import re

_PATTERNS = [
    re.compile(r"[가-힣]{2,4}\s*환자(?:님)?"),
    re.compile(r"(?i)\b(?:환자명|환자|성명|이름)\s*[:=]?\s*[가-힣A-Za-z][가-힣A-Za-z\s]{0,15}"),
    re.compile(r"\b\d{6}-?[1-4]\d{6}\b"),
    re.compile(r"\b\d{3}-\d{3,4}-\d{4}\b"),
    re.compile(r"\b01[016789]\d{7,8}\b"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
]


def mask_sensitive(value: object) -> str:
    text = str(value)
    for pattern in _PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    return text


class PrivacyFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.args:
            try:
                record.msg = record.msg % record.args
            except (TypeError, ValueError):
                record.msg = f"{record.msg} {record.args}"
            record.args = ()
        record.msg = mask_sensitive(record.msg)
        return True


def configure_logger(name: str = "recodoc", level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.addFilter(PrivacyFilter())
        logger.addHandler(handler)
    return logger


def migrate_legacy_log(
    log_dir: str | Path,
    *,
    legacy_name: str = "record_med.log",
    new_name: str = "recodoc.log",
) -> Path | None:
    """Rename a pre-rename log file once so existing history stays visible."""
    base = Path(log_dir)
    legacy = base / legacy_name
    target = base / new_name
    if not legacy.is_file() or target.exists():
        return None
    legacy.replace(target)
    for index in range(1, 4):
        old_backup = base / f"{legacy_name}.{index}"
        new_backup = base / f"{new_name}.{index}"
        if old_backup.is_file() and not new_backup.exists():
            old_backup.replace(new_backup)
    return target


def attach_file_handler(
    logger: logging.Logger,
    log_path: str | Path,
    *,
    max_bytes: int = 2 * 1024 * 1024,
    backup_count: int = 3,
) -> RotatingFileHandler:
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    resolved = str(path.resolve())
    for existing in logger.handlers:
        if isinstance(existing, RotatingFileHandler) and getattr(existing, "baseFilename", "") == resolved:
            return existing
    handler = RotatingFileHandler(resolved, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S"))
    handler.addFilter(PrivacyFilter())
    logger.addHandler(handler)
    return handler
