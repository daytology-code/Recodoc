from __future__ import annotations

import os
from pathlib import Path
import re
import sys

_VALID_TASK_NAME = re.compile(r"^[A-Za-z0-9 _-]{1,64}$")
_RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _validate_task_name(task_name: str) -> str:
    if not _VALID_TASK_NAME.match(task_name):
        raise ValueError(f"Invalid scheduled task name: {task_name!r}")
    return task_name


def _build_startup_command() -> str:
    executable = Path(sys.executable).resolve()
    if getattr(sys, "frozen", False):
        return f'"{executable}"'
    pythonw = executable.with_name("pythonw.exe")
    if pythonw.is_file():
        executable = pythonw
    script = Path(__file__).resolve().parents[1] / "Recodoc.pyw"
    if not script.is_file():
        script = Path(__file__).resolve().parents[1] / "main.py"
    return f'"{executable}" "{script}"'


def register_startup(task_name: str = "Recodoc") -> None:
    """Register Recodoc in HKCU Run registry key (works without admin rights, zero console flash)."""
    safe_name = _validate_task_name(task_name)
    if os.name != "nt":
        return
    import winreg

    command = _build_startup_command()
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, safe_name, 0, winreg.REG_SZ, command)


def remove_startup(task_name: str = "Recodoc") -> None:
    safe_name = _validate_task_name(task_name)
    if os.name != "nt":
        return
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, safe_name)
    except FileNotFoundError:
        pass


def is_startup_registered(task_name: str = "Recodoc") -> bool:
    safe_name = _validate_task_name(task_name)
    if os.name != "nt":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, safe_name)
            return True
    except FileNotFoundError:
        return False
