from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request

_OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"


def get_app_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def get_asset_path(filename: str) -> Path:
    base = get_app_base_dir()
    candidates = [
        base / "assets" / filename,
        base / "_internal" / "assets" / filename,
    ]
    for path in candidates:
        if path.is_file():
            return path
    return candidates[0]


def get_data_root() -> Path:
    if getattr(sys, "frozen", False):
        local_app_data = os.environ.get("LOCALAPPDATA")
        root = Path(local_app_data) / "Recodoc" if local_app_data else Path.home() / "Recodoc"
        root.mkdir(parents=True, exist_ok=True)
        return root
    return Path(__file__).resolve().parents[1]


def ensure_runtime_path() -> list[str]:
    """Ensure bundled bin/ and local Ollama directories are prepended to PATH once."""
    candidates = [get_app_base_dir() / "bin"]
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        base = Path(local_app_data) / "Programs"
        candidates.append(base / "Ollama")

    current_path = os.environ.get("PATH", "")
    existing = {part.strip().lower() for part in current_path.split(os.pathsep) if part.strip()}
    added: list[str] = []
    for folder in candidates:
        if folder.is_dir():
            text = str(folder)
            if text.lower() not in existing:
                added.append(text)
                existing.add(text.lower())

    if added:
        os.environ["PATH"] = os.pathsep.join(added) + (os.pathsep + current_path if current_path else "")
    return added


def _probe_ollama() -> bool:
    try:
        with urllib.request.urlopen(_OLLAMA_TAGS_URL, timeout=0.8):
            return True
    except Exception:
        return False


def _spawn_ollama(executable: str) -> None:
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(
        [executable, "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )


def ensure_ollama_running(
    *,
    probe=_probe_ollama,
    spawner=_spawn_ollama,
    ollama_executable: str | Path | None = None,
    wait_seconds: float = 0.0,
    sleep=time.sleep,
) -> bool:
    """Start local Ollama server silently in the background if it is not already listening."""
    if probe():
        return False
    exe_path: str | None = None
    if ollama_executable is not None:
        candidate = Path(ollama_executable)
        if candidate.is_file():
            exe_path = str(candidate)
    else:
        found = shutil.which("ollama")
        if found:
            exe_path = found
        else:
            local_app_data = os.environ.get("LOCALAPPDATA", "")
            if local_app_data:
                default_exe = Path(local_app_data) / "Programs" / "Ollama" / "ollama.exe"
                if default_exe.is_file():
                    exe_path = str(default_exe)
    if not exe_path:
        return False
    spawner(exe_path)
    if wait_seconds > 0:
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            if probe():
                return True
            sleep(0.5)
    return True


def launch_app() -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFont, QFontDatabase, QIcon
    from PySide6.QtWidgets import QApplication
    from app.gui import RecordMedWindow
    from app.gui_splash import BootWorker, SplashScreen
    from system.single_instance import SingleInstanceGuard, activate_existing_window

    guard = SingleInstanceGuard()
    if not guard.acquire():
        activate_existing_window("Recodoc")
        return

    try:
        data_root = get_data_root()
        os.chdir(data_root)

        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        app = QApplication.instance() or QApplication(sys.argv)
        app.setApplicationName("Recodoc")
        app.setApplicationDisplayName("Recodoc")

        # High-clarity typography: prefer Pretendard / Malgun Gothic with full hinting & antialiasing
        families = set(QFontDatabase.families())
        font_family = "Pretendard" if "Pretendard" in families else "Malgun Gothic"
        app_font = QFont(font_family, 9)
        app_font.setHintingPreference(QFont.HintingPreference.PreferFullHinting)
        app_font.setStyleStrategy(
            QFont.StyleStrategy.PreferAntialias | QFont.StyleStrategy.PreferQuality
        )
        app.setFont(app_font)

        ico_path = get_asset_path("recodoc.ico")
        if ico_path.is_file():
            app.setWindowIcon(QIcon(str(ico_path)))
        splash = SplashScreen()
        splash.show()
        app.processEvents()

        holder: dict[str, object] = {"guard": guard}

        def on_boot_ready() -> None:
            window = RecordMedWindow()
            holder["window"] = window
            window.show()
            splash.close()

        from ai.summary_worker import is_default_ollama_endpoint
        from system.config import load_config

        cfg = load_config()
        # Only boot the local Ollama daemon when the stock localhost endpoint is active;
        # a remote Tailscale / OpenAI-compatible server is managed outside this PC.
        worker = BootWorker(
            ensure_path_fn=ensure_runtime_path,
            ensure_ollama_fn=ensure_ollama_running,
            start_ollama=cfg.ai_summary_enabled and is_default_ollama_endpoint(cfg.summary_endpoint),
        )
        worker.status_changed.connect(splash.set_status)
        worker.finished_boot.connect(on_boot_ready)
        holder["worker"] = worker
        from app.qt_threads import shutdown_qthread
        app.aboutToQuit.connect(lambda: shutdown_qthread(worker, timeout_ms=3000))
        worker.start()

        code = app.exec()
    finally:
        guard.release()
    sys.exit(code)

