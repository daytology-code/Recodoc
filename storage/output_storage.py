from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
from typing import Iterable

from storage.paths import validate_save_dir


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_copy(source: str | Path, destination: str | Path) -> Path:
    source_path, destination_path = Path(source), Path(destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination_path.with_name(destination_path.name + ".tmp")
    shutil.copy2(source_path, temporary)
    with temporary.open("r+b") as file:
        os.fsync(file.fileno())
    temporary.replace(destination_path)
    return destination_path


def transfer_session(files: Iterable[str | Path], output_root: str | Path, *, relative_dir: str,
                     metadata: dict | None = None, processing_log: str | Path | None = None) -> Path:
    """Copy payload first; metadata and processing log are written after payload files."""
    root = validate_save_dir(output_root)
    target = (root / relative_dir).resolve()
    if target != root and root not in target.parents:
        raise ValueError("relative_dir must stay within the configured output folder")
    target.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for source in files:
        src = Path(source)
        dest = atomic_copy(src, target / src.name)
        manifest[src.name] = {"size": dest.stat().st_size, "sha256": sha256_file(dest)}
    metadata_obj = dict(metadata or {})
    metadata_obj["files"] = manifest
    metadata_tmp = target / "metadata.json.tmp"
    metadata_tmp.write_text(json.dumps(metadata_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with metadata_tmp.open("r+b") as file:
        os.fsync(file.fileno())
    metadata_tmp.replace(target / "metadata.json")
    if processing_log:
        atomic_copy(processing_log, target / "processing.log")
    return target


def verify_session(directory: str | Path) -> Path:
    target = Path(directory).resolve()
    metadata_path = target / "metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    failures = []
    for name, expected in metadata.get("files", {}).items():
        if Path(name).is_absolute() or Path(name).name != name:
            raise ValueError(f"Invalid manifest entry path: {name!r}")
        path = (target / name).resolve()
        if target not in path.parents:
            raise ValueError(f"Manifest entry escapes target directory: {name!r}")
        if not path.is_file():
            failures.append(f"missing:{name}")
        elif path.stat().st_size != expected["size"] or sha256_file(path) != expected["sha256"]:
            failures.append(f"mismatch:{name}")
    if failures:
        raise IOError("Output verification failed: " + ", ".join(failures))
    temporary = target / ".verified.tmp"
    temporary.write_text(json.dumps({"metadata_sha256": sha256_file(metadata_path)}, indent=2), encoding="utf-8")
    temporary.replace(target / ".verified")
    return target / ".verified"


def cleanup_local_wavs(paths: Iterable[str | Path], verified_dir: str | Path) -> None:
    if not (Path(verified_dir) / ".verified").is_file():
        raise PermissionError("Local WAV cleanup requires a .verified marker")
    for path in paths:
        Path(path).unlink(missing_ok=True)
