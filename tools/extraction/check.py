"""Extraction Playtest (card extraction 01): smoke checks that the engine change is inactive on stock Doom.

usage: check.py
Runs DOOM.WAD E1M1 with -norun, stock and with the DRLA set from play_drlax.bat, through quiet_run, with a private
config and no bridge. Passes when both exit 1337 (UZDoom's startup success code) and print no fatal error.
"""
import os
import subprocess
import sys
from pathlib import Path

BUILD = Path(os.environ.get("DD_BUILD", r"D:\dev\DoomDaggerfall-build"))
UZ = Path(os.environ.get("DD_UZDOOM", str(BUILD / "uzdoom-extraction" / "Release" / "uzdoom.exe")))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
CONFIG = BUILD / "extraction-check.ini"
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def run(name, extra):
    cmd = [sys.executable, QUIET, "--timeout", "90", "--", str(UZ), "-iwad", IWAD, *extra,
           "-config", str(CONFIG), "-norun", "-nosound", "-stdout", "+map", "E1M1"]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    out = proc.stdout + proc.stderr
    fatal = [f for f in FATAL if f in out]
    ok = proc.returncode == 1337 and not fatal
    print(f"{name}: exit {proc.returncode}, fatal {fatal or 'none'} -> {'PASS' if ok else 'FAIL'}")
    return ok


def main():
    results = [run("stock E1M1", []), run("DRLA E1M1", ["-file", *(str(MODS / n) for n in DRLA)])]
    print("check: PASS" if all(results) else "check: FAIL")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
