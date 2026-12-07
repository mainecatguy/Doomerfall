"""Paired test of Doomerfall's footsteps (UZDoom/src/playsim/dd_footsteps.cpp, DoomerfallFallState.cs ground flags).
Runs a play folder made by scripts/play/install.py with both real games on a private desktop, Daggerfall's sync test
character, and footsteps_probe.zs, with +dd_footstep_log 1. Sessions:
  town     DDT07154: walk, stand, run, jump at the start; walk on a path tile; walk inside a building
  dungeon  DDT07154: the start cycle, then through the dungeon door and walk inside
  water    DDT09183: walk/swim on Daggerfall's water tile (the swim test's sea spot)
Checks for each phase: no step while standing; walking and running give one step per 2.5 m (187.5 Doom units) of the
path walked, within one step; at most one step (the landing) in the jump phase. Prints the ground each phase played.

usage: run_footsteps.py <play folder> <out dir> [--only town|dungeon|water ...] [--timeout S]"""
import argparse, os, re, shutil, struct, subprocess, sys, time, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r"D:\dev\DoomDaggerfall\GameResources"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
STEP = 187.5
FATAL = ("FATAL", "VM execution aborted", "Script error", "Execution could not continue")
SESSIONS = {"town": ("DDT07154", 7154, "0"), "dungeon": ("DDT07154", 7154, "1"), "water": ("DDT09183", None, None)}


def ddt_doors(path):
    data = open(path, "rb").read()
    count, at, heads = struct.unpack("<i", data[4:8])[0], 8, []
    for _ in range(count):
        heads.append((data[at:at + 8].rstrip(b"\0").decode(), *struct.unpack("<II", data[at + 8:at + 16])))
        at += 16
    for name, raw, packed in heads:
        if name == "DDDOORS":
            text = zlib.decompress(data[at:at + packed]).decode()
            return [l.split() for l in text.splitlines() if l.strip()]
        at += packed
    return []


def launch(play, out, mode, timeout):
    mapname, group, door_type = SESSIONS[mode]
    run = os.path.join(out, mode)
    shutil.rmtree(run, ignore_errors=True)
    os.makedirs(os.path.join(run, "saves"))
    data = os.path.join(play, "data")
    door = "0, 0, 0, 0"
    if group:
        cache = os.path.join(data, "cache")
        town = next((os.path.join(cache, f) for f in (f"T{group:05d}W.ddt", f"T{group:05d}.ddt") if os.path.exists(os.path.join(cache, f))), None)
        if not town:
            sys.exit(f"no town file for {group} in {cache}")
        doors = [d for d in ddt_doors(town) if d[0] == door_type]
        if not doors:
            sys.exit(f"{town}: no door of type {door_type}")
        d = min(doors, key=lambda d: float(d[5]))  # the lowest: ruins also have door planes on upper floors
        door = ", ".join(d[3:8])
        print(f"{mode}: door {' '.join(d)}")
    text = open(os.path.join(HERE, "footsteps_probe.zs")).read().replace("@MODE@", mode).replace("@DOOR@", door) \
        .replace("@WATER_DX@", "29103.0").replace("@WATER_DY@", "-19876.0")
    pk3 = os.path.join(run, "probe.pk3")
    with zipfile.ZipFile(pk3, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FSTest" }\n')
    mods = [os.path.join(data, m) for m in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")]
    mods += [os.path.join(play, "dfitems.pk3"), os.path.join(play, "doomerfall.pk3"), pk3]
    uz = ["-config", os.path.join(run, "uz.ini"), "-savedir", os.path.join(run, "saves"), "-dfbridgelog", os.path.join(run, "uz.log"),
          "-ddtowncache", os.path.join(data, "cache"), "-ddconverter", os.path.join(data, "converter", "DungeonConverter.exe"),
          "-ddarena2", os.path.join(GAME, "DAGGER", "ARENA2"), "-noautoload", "-skill", "3", "+map", mapname, "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+logfile", "console.log", "+dd_footstep_log", "1"]
    df = ["-dfbridgelog", os.path.join(run, "df.log"), "-dfsynctest", os.path.join(GAME, "DAGGER"), "-screen-fullscreen", "0",
          "-screen-width", "640", "-screen-height", "360"]
    cmd = [sys.executable, QUIET, "--timeout", str(timeout), "--", os.path.join(play, "doomerfall-launcher.exe"), "--minimized", "--nodraw",
           "--uzdoom", os.path.join(play, "uzdoom", "uzdoom.exe"), "--dfu", os.path.join(play, "dfu", "DaggerfallUnity.exe"),
           "--iwad", os.path.join(GAME, "wads", "DOOM2.WAD"), "--uzdoom-cwd", run, "--log", os.path.join(run, "launcher.log")]
    for m in mods:
        cmd += ["--mod", m]
    for x in uz:
        cmd += ["--uzdoom-arg", x]
    for x in df:
        cmd += ["--dfu-arg", x]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    console = os.path.join(run, "log-console-log.txt")
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end:
        if proc.poll() is not None:
            reason = "exited"
            break
        time.sleep(0.5)
        log = open(console, errors="replace").read() if os.path.exists(console) else ""
        if any(k in log for k in FATAL):
            reason = "fatal"
            break
        if "FSTEST done" in log:
            reason = "finished"
            time.sleep(1)
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    return run, reason


def check(run, reason):
    lines = []
    for name in sorted(os.listdir(run)):
        if name.endswith((".txt", ".log")):
            lines += open(os.path.join(run, name), errors="replace").read().splitlines()
    fails = []
    if reason != "finished":
        fails.append(f"stopped: {reason}")
    for l in lines:
        if any(k in l for k in FATAL):
            fails.append(l.strip())
    steps = []  # (tic, ground, clip, volume)
    for l in lines:
        m = re.search(r"DDSTEP step (.+?) clip (\d+) volume ([\d.]+) tic (\d+)", l)
        if m:
            steps.append((int(m[4]), m[1], int(m[2]), float(m[3])))
    steps = sorted(set(steps))
    for l in lines:
        if l.startswith("FSTEST") and " begin " not in l and " end " not in l:
            print("   ", l)
    for l in lines:
        if "DDSTEP ground" in l:
            print("   ", l.strip())
    marks = [l for l in lines if l.startswith("FSTEST") and (" begin " in l or " end " in l)]
    pos_lines = [(i, l) for i, l in enumerate(lines) if l.startswith(("FSPOS", "FSTEST"))]
    begins = {}
    for l in marks:
        m = re.match(r"FSTEST (\S+) (begin|end) tic=(\d+) moved=([\d.]+) flags=(\d+) map=(\S+)", l)
        if not m:
            continue
        name, kind, tic = m[1], m[2], int(m[3])
        if kind == "begin":
            begins[name] = tic
            continue
        t0 = begins.get(name, tic)
        # the path length from the FSPOS samples between this phase's marks (console order)
        seg, inside, last, length = [], False, None, 0.0
        for _, pl in pos_lines:
            if pl.startswith(f"FSTEST {name} begin"):
                inside, last, length = True, None, 0.0
                continue
            if pl.startswith(f"FSTEST {name} end"):
                break
            if inside and pl.startswith("FSPOS"):
                x, y = map(float, pl.split()[1:3])
                if last is not None:
                    d = ((x - last[0]) ** 2 + (y - last[1]) ** 2) ** 0.5
                    if d < 256:
                        length += d
                last = (x, y)
        got = [s for s in steps if t0 < s[0] <= tic]
        grounds = sorted({s[1] for s in got})
        clips = sorted({s[2] for s in got})
        vols = sorted({s[3] for s in got})
        kind = name.split("-")[-1]
        want = length / STEP
        ok = True
        if kind.startswith("stand"):
            ok = len(got) == 0
        elif kind in ("walk", "run"):
            ok = abs(len(got) - want) <= 1.0 and (length < STEP or len(got) > 0)
        elif kind == "jump":
            ok = len(got) <= 1
        print(f"{'ok  ' if ok else 'FAIL'} {name:14s} tics {tic - t0:4d} path {length:7.1f} steps {len(got):2d} (want ~{want:.1f}) ground {grounds} clips {clips} volume {vols} map {m[6]} flags {m[5]}")
        if not ok:
            fails.append(f"{name}: {len(got)} steps over {length:.0f} units")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("play")
    ap.add_argument("out")
    ap.add_argument("--only", nargs="*", default=list(SESSIONS))
    ap.add_argument("--timeout", type=int, default=240)
    a = ap.parse_args()
    play, out = os.path.abspath(a.play), os.path.abspath(a.out)
    allfails = []
    for mode in a.only:
        run, reason = launch(play, out, mode, a.timeout)
        print(f"== {mode}: {reason} ({run})")
        fails = check(run, reason)
        allfails += [f"{mode}: {f}" for f in fails]
    for f in allfails:
        print("FAIL", f)
    print("FOOTSTEPS TEST", "PASS" if not allfails else "FAIL")
    sys.exit(1 if allfails else 0)


if __name__ == "__main__":
    main()
