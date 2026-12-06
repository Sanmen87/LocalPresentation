"""Compatibility entry point: use the running web backend for all study jobs."""
from pathlib import Path
from runpy import run_path

if __name__=="__main__":run_path(str(Path(__file__).with_name("web-resource-study.py")),run_name="__main__")
