from pathlib import Path
import os
import tempfile


def validate_save_dir(path: str | Path, *, create: bool = True) -> Path:
    """Ensure a destination exists and can be written to; SMB paths are checked by a real probe."""
    destination = Path(path).expanduser()
    if create:
        destination.mkdir(parents=True, exist_ok=True)
    if not destination.is_dir():
        raise NotADirectoryError(f"Save path is not a directory: {destination}")
    try:
        fd, probe = tempfile.mkstemp(prefix=".record_med_write_test_", dir=destination)
        os.close(fd)
        os.unlink(probe)
    except OSError as exc:
        raise PermissionError(f"Save directory is not writable: {destination}") from exc
    return destination.resolve()
