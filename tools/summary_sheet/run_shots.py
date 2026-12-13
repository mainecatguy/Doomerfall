"""Screenshots of the New Game summary sheet, as a Doomerfall flow session shows it (reflex list painted out) and as
plain Daggerfall Unity shows it. Stages this worktree's Daggerfall Unity build into a private portable folder (same
isolated settings as tools/attribute_help/run_shots.py), runs it on a private desktop with -dfsummarysheettest.
The screenshots show Daggerfall's art, so they stay in the review folder, outside the repo.

    python tools/summary_sheet/run_shots.py [--nostage]
"""
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "attribute_help"))
import run_shots as base  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\summary-sheet")


def run(dfu, mode):
    out = REVIEW / mode
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    extra = ["-dfsummarysheetplain"] if mode == "plain" else []
    code = subprocess.call([sys.executable, base.QUIET, "--timeout", "90", "--", str(dfu / "DaggerfallUnity.exe"),
                            "-dfmute", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800",
                            "-logFile", str(out / "player.log"), "-dfsummarysheettest", str(out), *extra],
                           stdin=subprocess.DEVNULL)
    report = out / "report.txt"
    text = report.read_text() if report.exists() else ""
    print(f"== {mode}: daggerfall exit {code}\n{text or 'no report'}")
    return code == 0 and "done" in text and (out / "summary.png").exists()


def main():
    dfu = REVIEW / "dfu"
    if "--nostage" not in sys.argv:
        base.stage(dfu)
    ok = [run(dfu, "doomerfall"), run(dfu, "plain")]
    print("PASS" if all(ok) else "FAIL")
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
