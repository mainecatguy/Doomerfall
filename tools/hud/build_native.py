"""Configures (once) and builds this worktree's UZDoom, bridge and launcher into the *-hud build trees."""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
for name, source in (("uzdoom", "UZDoom"), ("bridge", "bridge"), ("launcher", "launcher")):
    tree = BUILD / f"{name}-hud"
    with open(BUILD / f"{name}-hud-build.log", "w") as log:
        steps = [["cmake", "--build", str(tree), "--config", "Release", "--parallel", "6"]]
        if not (tree / "CMakeCache.txt").exists():
            steps.insert(0, ["cmake", "-S", str(REPO / source), "-B", str(tree), "-G", "Visual Studio 18 2026", "-A", "x64"])
        for step in steps:
            code = subprocess.call(step, stdout=log, stderr=subprocess.STDOUT)
            print(name, step[1], "exit", code, flush=True)
            if code:
                sys.exit(code)
