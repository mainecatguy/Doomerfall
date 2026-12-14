"""Point collision parity regression test: Daggerfall's colliders against UZDoom's real collision on a converted map.

Usage: python exact_parity.py <DungeonConverter.dll> <out dir> [dungeon ...] [--grid] [--pitch 8] [--reach] [--exe uzdoom.exe]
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
UZDOOM = os.environ.get("DD_PARITY_UZDOOM", r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe")  # a newer build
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
    global UZDOOM
    if "--exe" in args:  # another engine build
        UZDOOM = args[args.index("--exe") + 1]
        del args[args.index("--exe"):args.index("--exe") + 2]
    reach = "--reach" in args  # exteriors: sample only where Daggerfall's capsule flood gets (ExactReachCheck.cs)
    args = [a for a in args if a not in ("--grid", "--reach")]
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
        # group:<id>[:<margin>] = town, dungeon exterior or wilderness (--exact-exterior; samples only reachable layers);
        # space:<id> = building interior (--exact-shape). Each conversion also writes the samples or compares.
        kind = name.split(":")[0] if name.startswith(("group:", "space:")) else None
        env = dict(os.environ)
        mapname, wad = "MAP01", os.path.join(work, slug + ".wad")
        if kind:
            gid = name.split(":")[1]
            base = ["dotnet", dll, "--group", gid, "--ddt", os.path.join(work, "g.ddt"), "--out", work]
            if kind == "group":
                base += ["--span-exterior", "--exact-exterior", "--exact-no-metric"] + (["--parity-reach"] if reach else []) + (["--margin", name.split(":")[2]] if name.count(":") > 1 else [])
            else:
                base += ["--exact-shape"]; env["DD_KEEP_INTERIOR_WAD"] = work
            base += ["--exact-parity", par, "--parity-pitch", pitch]
        else:
            conv = ["dotnet", dll, name, "--out", work] + (["--grid-shape"] if grid else ["--exact-shape"])
            res = subprocess.run(conv, capture_output=True, text=True)
            if res.returncode:
                print("  convert failed\n" + res.stderr[-1500:]); bad += 1; continue
            base = ["dotnet", dll, name, "--out", work, "--exact-parity", par, "--parity-pitch", pitch]
        res = subprocess.run(base, capture_output=True, text=True, env=env)
        if kind == "group":
            ex = os.path.join(work, "exact")
            wad = os.path.join(ex, [f for f in os.listdir(ex) if f.endswith(".wad")][0])
        elif kind == "space":
            w = [f for f in os.listdir(work) if f.upper().startswith("DDS") and f.endswith(".wad")][0]
            wad, mapname = os.path.join(work, w), w[:-4]
        print("  " + (res.stdout.strip().splitlines() or ["(no output)"])[-1])
        if res.returncode:
            print("  sample step failed\n" + res.stderr[-1500:]); bad += 1; continue
        count = int(re.search(r"wrote (\d+)", res.stdout).group(1))
        tics = count // 4000 + 140
        with open(os.path.join(par, "doom.ini"), "w", newline="\n") as f:
            f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\nwin_maximized=false\n")
        with open(os.path.join(par, "run.cfg"), "w", newline="\n") as f:
            f.write(f"wait {tics}; quit\n")
        cmd = [sys.executable, QUIET, "--timeout", str(max(45, tics // 35 * 3 + 60)), "--cwd", par, "--", UZDOOM, "-iwad", IWAD,
               "-file", wad, os.path.join(HERE, "exact_parity"), os.path.join(par, "lumps"),
               "-config", os.path.join(par, "doom.ini"), "-nomonsters", "-skill", "3",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
               "+logfile", "parity.log", "+map", mapname, "+exec", "run.cfg"]
        qr = subprocess.run(cmd, capture_output=True, text=True)
        log = os.path.join(par, "parity.log")
        text = open(log, errors="replace").read() if os.path.exists(log) else qr.stdout  # quiet_run relays the console
        errors = [l for l in text.splitlines() if ("rror" in l or "FatalError" in l) and "DOOM2" not in l][:5]
        if "DFXDONE" not in text:
            print(f"  UZDoom did not finish the queries (errors: {errors or 'none'}); see {log}")
            print("  quiet_run: exit", qr.returncode, (qr.stdout + qr.stderr)[-1500:]); bad += 1; continue
        with open(os.path.join(par, "doom_answers.txt"), "w") as f:
            f.write("\n".join(l for l in text.splitlines() if l.startswith("DFXQ ")))
        res = subprocess.run(base, capture_output=True, text=True, env=env)
        print("\n".join("  " + l for l in res.stdout.splitlines() if not l.startswith(("Loading", "Location"))))
        if res.returncode:
            print("  compare failed\n" + res.stderr[-1500:]); bad += 1
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
