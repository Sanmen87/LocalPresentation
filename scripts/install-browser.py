"""Install the Chromium runtime into the workspace, never into a host-wide cache."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
environment = {**os.environ, "PLAYWRIGHT_BROWSERS_PATH": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", str(root / ".cache/ms-playwright"))}
subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], env=environment, check=True)
