"""Point collision parity regression test: Daggerfall's colliders against UZDoom's real collision on a converted map.

Usage: python exact_parity.py <DungeonConverter.dll> <out dir> [dungeon ...] [--grid] [--pitch 8]
For each dungeon: converts it (--exact-shape, or today's grid with --grid), lists sample points with the Daggerfall
side (ExactParity.cs), asks UZDoom (through quiet_run, private desktop) whether a standing body fits at each, and
reports invisible walls (blocked in Doom, free in Daggerfall), missing geometry (free in Doom, blocked in Daggerfall)
and missing floor. Writes <out>/<slug>/parity/exact_parity.txt and mismatches.txt. Exit 1 if any step failed.
See work/notes/20261203-135151.md.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UZDOOM = r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
DEFAULT = ["Privateer's Hold", "Scourg Barrow", "#1001", "#630439035", "#6634853", "#19021260", "#83032363"]


def main():
    args = sys.argv[1:]
    grid = "--grid" in args
    pitch = "8"
    if "--pitch" in args:
        pitch = args[args.index("--pitch") + 1]
        del args[args.index("--pitch"):args.index("--pitch") + 2]
    args = [a for a in args if a != "--grid"]
    dll, out = args[0], os.path.abspath(args[1])
    names = args[2:] or DEFAULT
    bad = 0
    for name in names:
        slug = re.sub(r"[^a-z0-9]", "", name.lower())
        work = os.path.join(out, slug)
        par = os.path.join(work, "parity")
        os.makedirs(par, exist_ok=True)
        for f in ("doom_answers.txt", "exact_parity.txt", "mismatches.txt", "parity.log"):
            if os.path.exists(os.path.join(par, f)):
                os.remove(os.path.join(par, f))
        print(f"== {name} ({'grid' if grid else 'exact'})", flush=True)
        conv = ["dotnet", dll, name, "--out", work] + (["--grid-shape"] if grid else ["--exact-shape"])
        res = subprocess.run(conv, capture_output=True, text=True)
        if res.returncode:
            print("  convert failed\n" + res.stderr[-1500:]); bad += 1; continue
        base = ["dotnet", dll, name, "--out", work, "--exact-parity", par, "--parity-pitch", pitch]
        res = subprocess.run(base, capture_output=True, text=True)
        print("  " + (res.stdout.strip().splitlines() or ["(no output)"])[-1])
        if res.returncode:
            print("  sample step failed\n" + res.stderr[-1500:]); bad += 1; continue
        count = int(re.search(r"wrote (\d+)", res.stdout).group(1))
        tics = count // 4000 + 140
        with open(os.path.join(par, "doom.ini"), "w", newline="\n") as f:
            f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\nwin_maximized=false\n")
        with open(os.path.join(par, "run.cfg"), "w", newline="\n") as f:
            f.write(f"wait {tics}; quit\n")
        cmd = [sys.executable, QUIET, "--timeout", str(max(45, tics // 35 + 40)), "--cwd", par, "--", UZDOOM, "-iwad", IWAD,
               "-file", os.path.join(work, slug + ".wad"), os.path.join(HERE, "exact_parity"), os.path.join(par, "lumps"),
               "-config", os.path.join(par, "doom.ini"), "-nomonsters", "-skill", "3",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
               "+logfile", "parity.log", "+map", "MAP01", "+exec", "run.cfg"]
        qr = subprocess.run(cmd, capture_output=True, text=True)
        log = os.path.join(par, "parity.log")
        text = open(log, errors="replace").read() if os.path.exists(log) else qr.stdout  # quiet_run relays the console
        errors = [l for l in text.splitlines() if ("rror" in l or "FatalError" in l) and "DOOM2" not in l][:5]
        if "DFXDONE" not in text:
            print(f"  UZDoom did not finish the queries (errors: {errors or 'none'}); see {log}")
            print("  quiet_run: exit", qr.returncode, (qr.stdout + qr.stderr)[-1500:]); bad += 1; continue
        with open(os.path.join(par, "doom_answers.txt"), "w") as f:
            f.write("\n".join(l for l in text.splitlines() if l.startswith("DFXQ ")))
        res = subprocess.run(base, capture_output=True, text=True)
        print("\n".join("  " + l for l in res.stdout.splitlines() if not l.startswith(("Loading", "Location"))))
        if res.returncode:
            print("  compare failed\n" + res.stderr[-1500:]); bad += 1
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
