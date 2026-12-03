"""Builds this worktree's UZDoom, bridge and launcher into existing build trees configured from this worktree path.

usage: build_native.py [SUFFIX]   (default "shoplvl": uzdoom-SUFFIX, bridge-SUFFIX, launcher-SUFFIX)
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
suffix = sys.argv[1] if len(sys.argv) > 1 else "shoplvl"
for name, source in (("uzdoom", "UZDoom"), ("bridge", "bridge"), ("launcher", "launcher")):
    tree = BUILD / f"{name}-{suffix}"
    cache = (tree / "CMakeCache.txt").read_text(errors="replace")
    if f"CMAKE_HOME_DIRECTORY:INTERNAL={(REPO / source).as_posix()}" not in cache:
        sys.exit(f"{tree} is not configured from {REPO / source}")
    with open(BUILD / f"{name}-{suffix}-build.log", "w") as log:
        code = subprocess.call(["cmake", "--build", str(tree), "--config", "Release", "--parallel", "6"], stdout=log, stderr=subprocess.STDOUT)
    print(name, "exit", code, flush=True)
    if code:
        sys.exit(code)
