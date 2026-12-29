from __future__ import annotations

from collections.abc import Callable
import hashlib
import hmac
import json
from pathlib import Path
import string
import subprocess
import tempfile
from urllib.parse import urlparse
import urllib.request

from domain.updater import APP_VERSION, ReleaseInfo, is_newer_version

_MAX_MANIFEST_BYTES = 256 * 1024


def _validate_update_url(url: str) -> str:
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.username or parsed.password:
        raise ValueError("Update URL must not embed credentials")
    if parsed.scheme == "https":
        return cleaned
    if parsed.scheme == "http" and (parsed.hostname or "").lower() in ("127.0.0.1", "localhost"):
        return cleaned
    raise ValueError(f"Update URL must use HTTPS: {url!r}")


def _validate_sha256(value: str) -> str:
    digest = value.strip().lower()
    if len(digest) != 64 or any(ch not in string.hexdigits for ch in digest):
        raise ValueError("Invalid SHA-256 checksum in update manifest")
    return digest


def check_for_update(
    manifest_url: str,
    *,
    current_version: str = APP_VERSION,
    timeout: float = 5.0,
    opener=urllib.request.urlopen,
) -> ReleaseInfo | None:
    """Fetch remote latest.json and return ReleaseInfo if a newer version is available."""
    safe_url = _validate_update_url(manifest_url)
    req = urllib.request.Request(safe_url, headers={"User-Agent": f"Recodoc/{current_version}"})
    with opener(req, timeout=timeout) as resp:
        final_url = resp.geturl() if hasattr(resp, "geturl") else safe_url
        _validate_update_url(final_url)
        raw = resp.read(_MAX_MANIFEST_BYTES + 1)
    if len(raw) > _MAX_MANIFEST_BYTES:
        raise ValueError("Update manifest is too large")
    data = json.loads(raw.decode("utf-8"))
    latest_ver = str(data.get("version", "")).strip()
    if not latest_ver or not is_newer_version(current_version, latest_ver):
        return None
    download_url = _validate_update_url(str(data.get("download_url", "")))
    sha256 = _validate_sha256(str(data.get("sha256", "")))
    return ReleaseInfo(
        version=latest_ver,
        released_at=str(data.get("released_at", "")),
        download_url=download_url,
        sha256=sha256,
        notes=str(data.get("notes", "")),
        size_mb=float(data["size_mb"]) if data.get("size_mb") is not None else None,
    )


def download_and_verify_installer(
    release: ReleaseInfo,
    *,
    dest_dir: str | Path | None = None,
    on_progress: Callable[[int, str], None] | None = None,
    timeout: int = 300,
    opener=urllib.request.urlopen,
) -> Path:
    """Download installer to a temporary path, emit % progress, and verify SHA-256."""
    safe_url = _validate_update_url(release.download_url)
    expected_sha256 = _validate_sha256(release.sha256)
    target_dir = Path(dest_dir) if dest_dir is not None else Path(tempfile.gettempdir())
    target_dir.mkdir(parents=True, exist_ok=True)
    final_path = target_dir / f"Recodoc_Setup_v{release.version}.exe"
    tmp_path = final_path.with_suffix(".exe.tmp")

    req = urllib.request.Request(safe_url, headers={"User-Agent": f"Recodoc/{APP_VERSION}"})
    digest = hashlib.sha256()
    if on_progress:
        on_progress(0, f"v{release.version} 설치 파일 다운로드 시작...")

    try:
        with opener(req, timeout=timeout) as resp:
            final_url = resp.geturl() if hasattr(resp, "geturl") else safe_url
            _validate_update_url(final_url)
            total = int(resp.headers.get("Content-Length") or 0)
            downloaded = 0
            with tmp_path.open("wb") as fh:
                while chunk := resp.read(1024 * 256):
                    fh.write(chunk)
                    digest.update(chunk)
                    downloaded += len(chunk)
                    if total > 0 and on_progress:
                        pct = min(99, max(1, int(downloaded * 100 / total)))
                        on_progress(pct, f"v{release.version} 다운로드 중... {pct}% ({downloaded / 1048576:.1f} MB)")

        actual = digest.hexdigest().lower()
        if not hmac.compare_digest(actual, expected_sha256):
            tmp_path.unlink(missing_ok=True)
            raise ValueError("설치 파일 무결성(SHA-256) 검증에 실패했습니다.")

        tmp_path.replace(final_path)
        if on_progress:
            on_progress(100, f"v{release.version} 무결성 검증 완료 (100%)")
        return final_path
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def launch_installer(installer_path: str | Path) -> None:
    """Launch Inno Setup installer silently to close, update, and restart Recodoc."""
    subprocess.Popen(
        [
            str(Path(installer_path).resolve()),
            "/SILENT",
            "/CLOSEAPPLICATIONS",
            "/RESTARTAPPLICATIONS",
        ],
        close_fds=True,
    )
