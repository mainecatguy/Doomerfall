"""Stock DOOM.WAD E1M1, plain and with the DRLA set of play_drlax.bat: starts, plays 5 s with sound on (muted), quits.

usage: e1m1_check.py --exe UZDOOM --out DIR
Prints each run's exit code and any fatal or DDWEATHER line (none expected: the weather code runs only on Daggerfall maps).
"""
import argparse
import os
import subprocess
import sys

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
DRLA = [os.path.join(MODS, n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
BAD = ("FATAL", "VM execution aborted", "Execution could not continue", "DDWEATHER")
KNOWN = "Script error"  # DRLA Monsters prints three non-fatal ones (translation, menudef) on builds before this change too


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    ok = True
    for name, files in (("stock", []), ("drla", DRLA)):
        command = [sys.executable, QUIET, "--timeout", "40", "--cwd", args.out, "--sound", "--", args.exe, "-iwad", IWAD,
                   *(["-file", *files] if files else []), "-config", os.path.join(args.out, name + ".ini"), "-skill", "3",
                   "-stdout", "+snd_mastervolume", "0", "+snd_musicvolume", "0", "+i_pauseinbackground", "0",
                   "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "E1M1", "+wait 175; quit"]
        log = os.path.join(args.out, name + ".out")
        with open(log, "w") as f:
            code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
        text = open(log, errors="replace").read()
        bad = [l for l in text.splitlines() if any(k in l for k in BAD)]
        reached = "E1M1" in text
        known = sum(KNOWN in l for l in text.splitlines())
        print(f"{name}: exit {code}, E1M1 {'reached' if reached else 'NOT reached'}, {len(bad)} bad lines, {known} known script errors")
        for l in bad[:10]:
            print("  " + l[:200])
        ok = ok and code == 0 and reached and not bad
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
