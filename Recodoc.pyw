import multiprocessing as mp
import os
from pathlib import Path
import sys
import tempfile

from app.launcher import launch_app

if __name__ == "__main__":
    mp.freeze_support()
    if "--self-test" in sys.argv:
        from app.selftest import run_selftest

        idx = sys.argv.index("--self-test")
        if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith("-"):
            report = Path(sys.argv[idx + 1])
        else:
            report = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / "recodoc_selftest.txt"
        sys.exit(run_selftest(report))
    launch_app()
