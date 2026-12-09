"""Builds this worktree's UZDoom and bridge for the death mask test (tools/death_masks, bugfix 2026-12-08).

usage: build.py   logs go to REVIEW (D:\\dev\\DoomDaggerfall-loop\\review\\death-masks)
Then: paired.py (tools/quest_foe_changes) with QF_REVIEW, QF_UZ and QF_BRIDGE set to these folders, as run.bat does.
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\death-masks")
TARGETS = (("uzdoom-bugfixb", "UZDoom"), ("bridge-bugfixb", "bridge"), ("launcher-bugfixb", "launcher"))  # the launcher makes the session, so it needs the header too


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for folder, source in TARGETS:
        target, log = BUILD / folder, REVIEW / f"{folder}-build.log"
        with open(log, "w") as out:
            if not (target / "CMakeCache.txt").exists():
                subprocess.call(["cmake", "-S", str(REPO / source), "-B", str(target), "-G", "Visual Studio 18 2026", "-A", "x64"],
                                stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            code = subprocess.call(["cmake", "--build", str(target), "--config", "Release", "--parallel", "6"],
                                   stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        print(folder, "exit", code)
        if code:
            sys.exit(code)


if __name__ == "__main__":
    main()
