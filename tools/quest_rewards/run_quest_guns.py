"""Checks that quest weapons become Doom guns of the matching tier (goal questrewards, work/notes/20261204-233432.md).

    python tools/quest_rewards/run_quest_guns.py STAGE_DIR [--settings PATH]

Copies this worktree's Builds/Windows64 into STAGE_DIR (outside the repo) with private settings and a private registry
key, starts it on a private desktop with -dfquestguntest (DoomerfallQuestGunTest: no Doom needed), prints the report's
summary and every FAIL line, and exits 0 only when the report ends with zero failures.
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
DAGGER = Path(r"D:\dev\DoomDaggerfall\GameResources\DAGGER")
SETTINGS = Path(r"D:\dev\DoomDaggerfall-loop\review\ammo-pile\dfu\PortableAppdata\settings.ini")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage")
    ap.add_argument("--settings", default=str(SETTINGS))
    a = ap.parse_args()
    stage = Path(a.stage)
    dfu, out = stage / "dfu", stage / "questguns"
    shutil.rmtree(dfu, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, ignore=shutil.ignore_patterns("*.pdb"))
    (dfu / "Portable.txt").write_text("")
    install.isolate_registry(dfu)
    (dfu / "PortableAppdata").mkdir(exist_ok=True)
    ini = Path(a.settings).read_text()
    ini = re.sub(r"(?m)^MyDaggerfallPath = .*$", lambda m: "MyDaggerfallPath = " + str(DAGGER), ini)
    (dfu / "PortableAppdata" / "settings.ini").write_text(ini)
    start = time.time()
    code = subprocess.call([sys.executable, QUIET, "--timeout", "150", "--", str(dfu / "DaggerfallUnity.exe"),
                            "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360",
                            "-dfquestguntest", str(out)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    print(f"daggerfall exit {code} after {time.time() - start:.1f} s")
    report = out / "report.txt"
    if not report.exists():
        print("no report.txt")
        return 1
    text = report.read_text(errors="replace")
    for line in text.splitlines():
        if line.startswith(("FAIL", "set ", "result:")) or " tiers:" in line or "weapons rolled" in line or line.startswith("PASS control"):
            print(line)
    m = re.search(r"result: (\d+) pass, (\d+) fail", text)
    return 0 if m and int(m.group(2)) == 0 and int(m.group(1)) > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
