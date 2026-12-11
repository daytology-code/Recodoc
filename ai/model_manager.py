from __future__ import annotations

from collections.abc import Callable
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

from ai.summary_worker import validate_ollama_endpoint
from app.launcher import ensure_ollama_running
from domain.ai_models import HardwareProfile

_DEFAULT_BASE = "http://127.0.0.1:11434"
_OLLAMA_DOWNLOAD_URL = "https://ollama.com/download/OllamaSetup.exe"
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _api_url(base_url: str, path: str) -> str:
    cleaned = base_url.rstrip("/")
    full = f"{cleaned}{path}"
    validate_ollama_endpoint(full)
    return full


def detect_gpu_info() -> tuple[str, float | None]:
    """Return (gpu_name, total_vram_gb) using nvidia-smi without flashing a console window."""
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5,
            creationflags=_NO_WINDOW,
        )
        if res.returncode == 0 and res.stdout.strip():
            first = res.stdout.strip().splitlines()[0]
            parts = [p.strip() for p in first.split(",")]
            if len(parts) >= 2:
                return parts[0], round(float(parts[1]) / 1024.0, 1)
    except Exception:
        pass
    return "CPU / 내장 GPU", None


def detect_total_ram_gb() -> float | None:
    """Return total installed physical RAM in GB using Windows GlobalMemoryStatusEx."""
    if sys.platform != "win32":
        return None
    try:
        class _MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = _MemoryStatusEx()
        status.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return round(status.ullTotalPhys / (1024 ** 3), 1)
    except Exception:
        pass
    return None


def detect_hardware_profile() -> HardwareProfile:
    """Detect GPU/VRAM, system RAM, and CPU core count for automatic LLM recommendation."""
    gpu_name, vram_gb = detect_gpu_info()
    ram_gb = detect_total_ram_gb()
    cores = os.cpu_count() or 1
    return HardwareProfile(
        gpu_name=gpu_name,
        vram_gb=vram_gb,
        ram_gb=ram_gb,
        cpu_cores=cores,
    )


def is_ollama_installed() -> bool:
    if shutil.which("ollama"):
        return True
    local = os.environ.get("LOCALAPPDATA", "")
    return bool(local and (Path(local) / "Programs" / "Ollama" / "ollama.exe").is_file())


def list_installed_models(
    *,
    base_url: str = _DEFAULT_BASE,
    opener=urllib.request.urlopen,
) -> list[dict]:
    url = _api_url(base_url, "/api/tags")
    if opener is urllib.request.urlopen:
        ensure_ollama_running(wait_seconds=6.0)
    req = urllib.request.Request(url, method="GET")
    with opener(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return list(data.get("models", []))


def pull_model(
    model_name: str,
    *,
    base_url: str = _DEFAULT_BASE,
    on_progress: Callable[[int, str], None] | None = None,
    opener=urllib.request.urlopen,
) -> None:
    """Download a new LLM or update an existing LLM to its latest version, streaming % progress."""
    name = model_name.strip()
    if not name:
        raise ValueError("모델 이름을 입력해 주세요.")
    url = _api_url(base_url, "/api/pull")
    if opener is urllib.request.urlopen:
        ensure_ollama_running(wait_seconds=12.0)

    payload = json.dumps({"name": name, "stream": True}).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    if on_progress:
        on_progress(0, f"{name} 다운로드/업데이트 준비 중...")

    with opener(req, timeout=600) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            item = json.loads(line)
            if "error" in item:
                raise RuntimeError(str(item["error"]))
            status = str(item.get("status", ""))
            total = item.get("total") or 0
            completed = item.get("completed") or 0
            if total > 0:
                pct = min(99, max(1, int(completed * 100 / total)))
                done_gb = completed / (1024 ** 3)
                tot_gb = total / (1024 ** 3)
                if on_progress:
                    on_progress(pct, f"{name} · {pct}% ({done_gb:.2f} / {tot_gb:.2f} GB)")
            elif status == "success":
                if on_progress:
                    on_progress(100, f"{name} 설치/업데이트 완료 (100%)")
            elif status and on_progress:
                on_progress(5, f"{name} · {status}")


def delete_model(
    model_name: str,
    *,
    base_url: str = _DEFAULT_BASE,
    opener=urllib.request.urlopen,
) -> None:
    name = model_name.strip()
    if not name:
        raise ValueError("삭제할 모델 이름이 비어 있습니다.")
    url = _api_url(base_url, "/api/delete")
    if opener is urllib.request.urlopen:
        ensure_ollama_running(wait_seconds=6.0)
    payload = json.dumps({"name": name}).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="DELETE"
    )
    with opener(req, timeout=30):
        pass


def install_ollama_silent(on_progress: Callable[[int, str], None] | None = None) -> None:
    """Download and silently install Ollama for Windows with real-time % progress."""
    dest = Path(tempfile.gettempdir()) / "Recodoc_OllamaSetup.exe"
    if on_progress:
        on_progress(2, "Ollama 공식 설치 파일 다운로드 중...")
    req = urllib.request.Request(_OLLAMA_DOWNLOAD_URL, headers={"User-Agent": "Recodoc/1.1"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        with dest.open("wb") as fh:
            while chunk := resp.read(1024 * 256):
                fh.write(chunk)
                downloaded += len(chunk)
                if total > 0 and on_progress:
                    pct = min(80, max(2, int(downloaded * 80 / total)))
                    on_progress(pct, f"Ollama 다운로드 중... {pct}% ({downloaded / 1048576:.0f} MB)")
    if on_progress:
        on_progress(85, "Ollama 무인 설치 진행 중... (잠시만 기다려 주세요)")
    subprocess.run(
        [str(dest), "/VERYSILENT", "/NORESTART"],
        check=True,
        creationflags=_NO_WINDOW,
    )
    dest.unlink(missing_ok=True)
    if on_progress:
        on_progress(95, "Ollama 로컬 서버 기동 중...")
    ensure_ollama_running(wait_seconds=15.0)
    if on_progress:
        on_progress(100, "Ollama 설치 및 서버 준비 완료 (100%)")
