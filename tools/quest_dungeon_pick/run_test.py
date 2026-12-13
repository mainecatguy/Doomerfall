"""Runs Daggerfall Unity's quest dungeon pick test (DoomerfallQuestDungeonPickTest) on this checkout's build.

usage: python tools/quest_dungeon_pick/run_test.py [--seeds N] [--out DIR]

Stages daggerfall-unity-master/Builds/Windows64 into DIR/dfu (portable, own registry key, settings pointing at the
game data), starts it through quiet_run with -dfquestdungeonpicktest, prints report.txt and exits 0 on RESULT PASS.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
SETTINGS = Path(r"D:\dev\DoomDaggerfall-loop\review\doom-items\dfu\PortableAppdata")  # read only


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--out", type=Path, default=Path(r"D:\dev\DoomDaggerfall-loop\review\quest-dungeon-pick"))
    args = ap.parse_args()
    dfu = args.out / "dfu"
    if dfu.exists():
        shutil.rmtree(dfu)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, ignore=shutil.ignore_patterns("*.pdb"))
    (dfu / "Portable.txt").write_text("")
    install.isolate_registry(dfu)
    (dfu / "PortableAppdata").mkdir()
    for name in ("settings.ini", "KeyBinds.txt"):
        shutil.copy2(SETTINGS / name, dfu / "PortableAppdata" / name)
    ini = dfu / "PortableAppdata" / "settings.ini"
    ini.write_text(re.sub(r"(?m)^MyDaggerfallPath = .*$", lambda m: "MyDaggerfallPath = " + str(GAME / "DAGGER"), ini.read_text()))

    report_dir = args.out / "report"
    shutil.rmtree(report_dir, ignore_errors=True)
    code = subprocess.call([sys.executable, QUIET, "--timeout", "600", "--", str(dfu / "DaggerfallUnity.exe"),
                            "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360",
                            "-logFile", str(args.out / "player.log"),
                            "-dfquestdungeonpicktest", str(report_dir), str(args.seeds)], stdin=subprocess.DEVNULL)
    report = report_dir / "report.txt"
    body = report.read_text(errors="replace") if report.exists() else "(no report)"
    print(f"daggerfall exit {code}")
    print(body)
    sys.exit(0 if "RESULT PASS" in body else 1)


if __name__ == "__main__":
    main()
