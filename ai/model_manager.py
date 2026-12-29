from __future__ import annotations

from collections.abc import Callable
import ctypes
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from urllib.parse import urlparse

from ai.summary_worker import validate_ollama_endpoint
from app.launcher import ensure_ollama_running
from domain.ai_models import HardwareProfile
from domain.updater import APP_VERSION
from system.logger import mask_sensitive

_DEFAULT_BASE = "http://127.0.0.1:11434"
_OLLAMA_DOWNLOAD_URL = "https://ollama.com/download/OllamaSetup.exe"
_MIN_INSTALLER_BYTES = 1024 * 1024  # 1 MiB sanity floor for the Ollama installer
_MODEL_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,127}$")
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def validate_model_name(model_name: str) -> str:
    """Allow only Ollama-style model references (e.g. qwen3.5:4b, hf.co/user/repo:Q4_K_M)."""
    name = str(model_name or "").strip()
    if not name:
        raise ValueError("모델 이름을 입력해 주세요.")
    if ".." in name or not _MODEL_NAME_PATTERN.fullmatch(name):
        raise ValueError("모델 이름에 사용할 수 없는 문자가 포함되어 있습니다.")
    return name


def _api_url(base_url: str, path: str) -> str:
    cleaned = base_url.rstrip("/")
    full = f"{cleaned}{path}"
    validate_ollama_endpoint(full)
    return full


def _is_default_ollama_base(base_url: str) -> bool:
    parsed = urlparse(str(base_url).strip())
    host = (parsed.hostname or "").lower()
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return host in ("127.0.0.1", "localhost") and port == 11434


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


def verify_windows_signature(
    path: str | Path,
    *,
    runner=subprocess.run,
) -> tuple[bool, str]:
    """Verify an installer's Authenticode signature before executing it.

    Returns (is_valid, signer_or_status). On non-Windows hosts verification is skipped.
    """
    if sys.platform != "win32":
        return True, "non-windows"
    target = Path(path).resolve()
    escaped = str(target).replace("'", "''")
    script = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
        f"$sig = Get-AuthenticodeSignature -LiteralPath '{escaped}'; "
        "Write-Output $sig.Status.ToString(); "
        "if ($sig.SignerCertificate) { Write-Output $sig.SignerCertificate.Subject }"
    )
    try:
        res = runner(
            [
                "powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive",
                "-ExecutionPolicy", "Bypass", "-Command", script,
            ],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=30,
            creationflags=_NO_WINDOW,
        )
    except Exception as exc:
        return False, f"signature check error: {exc}"
    lines = [line.strip() for line in (getattr(res, "stdout", "") or "").splitlines() if line.strip()]
    status = lines[0] if lines else "UnknownError"
    subject = lines[1] if len(lines) > 1 else status
    return status == "Valid", subject


def list_installed_models(
    *,
    base_url: str = _DEFAULT_BASE,
    opener=urllib.request.urlopen,
) -> list[dict]:
    url = _api_url(base_url, "/api/tags")
    if opener is urllib.request.urlopen and _is_default_ollama_base(base_url):
        ensure_ollama_running(wait_seconds=6.0)
    req = urllib.request.Request(url, headers={"User-Agent": f"Recodoc/{APP_VERSION}"}, method="GET")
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
    name = validate_model_name(model_name)
    url = _api_url(base_url, "/api/pull")
    if opener is urllib.request.urlopen and _is_default_ollama_base(base_url):
        ensure_ollama_running(wait_seconds=12.0)

    payload = json.dumps({"name": name, "stream": True}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": f"Recodoc/{APP_VERSION}"},
        method="POST",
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
    name = validate_model_name(model_name)
    url = _api_url(base_url, "/api/delete")
    if opener is urllib.request.urlopen and _is_default_ollama_base(base_url):
        ensure_ollama_running(wait_seconds=6.0)
    payload = json.dumps({"name": name}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": f"Recodoc/{APP_VERSION}"},
        method="DELETE",
    )
    with opener(req, timeout=30):
        pass


def install_ollama_silent(on_progress: Callable[[int, str], None] | None = None) -> None:
    """Download, Authenticode-verify, and silently install Ollama for Windows with % progress."""
    dest = Path(tempfile.gettempdir()) / "Recodoc_OllamaSetup.exe"
    if on_progress:
        on_progress(2, "Ollama 공식 설치 파일 다운로드 중...")
    req = urllib.request.Request(
        _OLLAMA_DOWNLOAD_URL,
        headers={"User-Agent": f"Recodoc/{APP_VERSION}"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        final_url = resp.geturl() if hasattr(resp, "geturl") else _OLLAMA_DOWNLOAD_URL
        parsed = urlparse(final_url)
        if parsed.scheme != "https" or (parsed.hostname or "").lower() not in {
            "ollama.com", "www.ollama.com", "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com",
        }:
            raise RuntimeError(f"Ollama 다운로드 주소를 신뢰할 수 없습니다: {mask_sensitive(final_url)}")
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        with dest.open("wb") as fh:
            while chunk := resp.read(1024 * 256):
                fh.write(chunk)
                downloaded += len(chunk)
                if total > 0 and on_progress:
                    pct = min(75, max(2, int(downloaded * 75 / total)))
                    on_progress(pct, f"Ollama 다운로드 중... {pct}% ({downloaded / 1048576:.0f} MB)")
    if dest.stat().st_size < _MIN_INSTALLER_BYTES:
        dest.unlink(missing_ok=True)
        raise RuntimeError("Ollama 설치 파일 다운로드가 비정상적으로 작습니다.")
    if on_progress:
        on_progress(80, "Ollama 설치 파일 디지털 서명 확인 중...")
    valid, detail = verify_windows_signature(dest)
    if not valid:
        dest.unlink(missing_ok=True)
        raise RuntimeError(f"Ollama 설치 파일의 디지털 서명을 확인할 수 없습니다. ({mask_sensitive(detail)})")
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
