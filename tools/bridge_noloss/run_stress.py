"""Builds this worktree's bridge and runs bridge_stress (no window), writing the log to the review folder.

usage: python tools/bridge_noloss/run_stress.py [--no-build]
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUILD = Path(r"D:\dev\DoomDaggerfall-build\bridge-noloss")
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\bridge-noloss")


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    if "--no-build" not in sys.argv:
        with open(REVIEW / "bridge-build.log", "w") as out:
            if not (BUILD / "CMakeCache.txt").exists():
                subprocess.call(["cmake", "-S", str(REPO / "bridge"), "-B", str(BUILD), "-G", "Visual Studio 18 2026", "-A", "x64"],
                                stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            if subprocess.call(["cmake", "--build", str(BUILD), "--config", "Release", "--parallel", "6"],
                               stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL):
                sys.exit("build failed; see " + str(REVIEW / "bridge-build.log"))
    log = REVIEW / "bridge_stress.log"
    with open(log, "w") as out, open(REVIEW / "bridge_stress.stderr.log", "w") as err:
        code = subprocess.call([str(BUILD / "Release" / "bridge_stress.exe")], stdout=out, stderr=err,
                               stdin=subprocess.DEVNULL, timeout=600)
    print(log.read_text())
    faults = (REVIEW / "bridge_stress.stderr.log").read_text().splitlines()
    print(f"stderr: {len(faults)} lines (expected: the deliberate refusals and gaps of the limit tests)")
    for line in faults[:12]:
        print("  " + line)
    print("exit", code)
    sys.exit(code)


if __name__ == "__main__":
    main()
