"""The save fallback from Doom's title screen: a save whose Doom half no longer fits, loaded before any game runs.

usage: quiet_run.py --timeout 300 -- python title_check.py <play folder> <save.zds made on an older map>
Run fallback_check.py first; its run-checks/fallback-before/saves/before.zds is such a save.
"""
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "quiet_console"))


def main():
    play, save = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    sys.argv.append(f"review={play}")
    import quiet_console as qc
    s = qc.Session("fallback-title", False, ["-dfflow"], ["-dfflow", qc.DAGGER])
    ok = False
    try:
        if s.wait(lambda: "flow: Daggerfall is ready behind Doom's title" in qc.read(s.df_log), 90, "Daggerfall ready at the title"):
            time.sleep(5.0)  # Doom's title has settled
            shutil.copy2(save, s.run / "saves" / "old.zds")
            s.con("load old")
            ok = s.wait(lambda: "both games running from Daggerfall's half" in qc.read(s.uz_log), 180, "fallback arrival")
            s.step("loaded", 4.0)
            print("loaded at", s.ask("pos"))
    finally:
        s.close()
        s.report()
    uz, df = qc.read(s.uz_log), qc.read(s.df_log)
    fatal = [l for l in qc.read(s.console).splitlines() if any(k in l for k in qc.FATAL)]
    checks = [
        (not fatal, f"no fatal error {fatal[:2]}"),
        (ok and bool(re.search(r"load \d+: Doom's half left out", uz)), "loaded from the title through the fallback"),
        ("told the player the save is out of date" in df and (s.run / "loaded-box.png").exists(), "the message box was shown"),
    ]
    for passed, what in checks:
        print("PASS" if passed else "FAIL", what)
    sys.exit(0 if all(p for p, _ in checks) else 1)


if __name__ == "__main__":
    main()
