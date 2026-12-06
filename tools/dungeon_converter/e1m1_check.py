"""Stock check for an engine change: DOOM.WAD E1M1, stock and with the DRLA set (as play_drlax.bat), through quiet_run.

usage: e1m1_check.py <uzdoom.exe> <run dir>
Each launch runs until quiet_run's timeout (exit 124 is expected); the log must show E1M1 entered and no fatal error.
"""
import re
import subprocess
import sys
from pathlib import Path

GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
DRLA = [MODS / m for m in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]


def main():
    exe, run = sys.argv[1], Path(sys.argv[2]).resolve()
    run.mkdir(parents=True, exist_ok=True)
    bad = 0
    for tag, files, timeout in (("stock", [], 25), ("drla", DRLA, 35)):
        cmd = [sys.executable, QUIET, "--timeout", str(timeout), "--cwd", str(run), "--", exe, "-iwad", str(GAME / "wads" / "DOOM.WAD")]
        if files:
            cmd += ["-file", *map(str, files)]
        cmd += ["-config", str(run / f"{tag}.ini"), "-skill", "3", "+map", "E1M1", "+logfile", f"{tag}.log",
                "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
        code = subprocess.call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        logs = list(run.glob(f"*{tag}*log*.txt")) + list(run.glob(f"{tag}.log"))
        text = "".join(p.read_text(errors="replace") for p in logs)
        entered = "E1M1" in text and "Hangar" in text
        fatal = [l for l in text.splitlines() if re.search(r"\bFATAL\b|Unhandled exception|\bcrash", l)]  # not DRLA's "Midas_Statue_Fatality"
        ok = entered and not fatal and code == 124
        bad += not ok
        print(f"E1M1 {tag}: exit {code} entered {entered} fatal {len(fatal)} -> {'PASS' if ok else 'FAIL'}")
        for l in fatal[:3]:
            print("  " + l)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
