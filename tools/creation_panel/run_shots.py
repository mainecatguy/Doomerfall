"""Screenshots and checks of character creation's attribute screen, with the bonus panel hidden and in plain mode.

Stages this worktree's Daggerfall Unity build (Builds/Windows64) into a private portable folder, then runs it twice on
a private desktop with -dfcreationpaneltest (DoomerfallCreationBonusPanelTest.cs). The screenshots show Daggerfall's
art, so they stay in the review folder, outside the repo.

    python tools/creation_panel/run_shots.py [--nostage]
"""
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "attribute_help"))
import run_shots as base  # noqa: E402  (staging with private settings, and quiet_run's path)

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\creation-panel")


def run(dfu, mode):
    out = REVIEW / mode
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    extra = ["-dfcreationpanelplain"] if mode == "plain" else []
    code = subprocess.call([sys.executable, base.QUIET, "--timeout", "90", "--", str(dfu / "DaggerfallUnity.exe"),
                            "-dfmute", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800",
                            "-logFile", str(out / "player.log"), "-dfcreationpaneltest", str(out), *extra],
                           stdin=subprocess.DEVNULL)
    report = out / "report.txt"
    text = report.read_text() if report.exists() else ""
    print(f"== {mode}: daggerfall exit {code}")
    print(text or "no report")
    return code == 0 and "done" in text and "FAIL" not in text and "error" not in text


def main():
    dfu = REVIEW / "dfu"
    if "--nostage" not in sys.argv:
        base.stage(dfu)
    results = [run(dfu, "hidden"), run(dfu, "plain")]
    print("PASS" if all(results) else "FAIL")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
