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
SESSIONS = {"town": ("DDT07154", 7154, "0"), "dungeon": ("DDT07154", 7154, "1"), "water": ("DDT09183", None, None),
            "building": ("DDT07154", 7154, "0"), "shallow": ("DDT09183", None, None)}
MONTH = None  # --month: Daggerfall's month for the sync test character (-dfsyncmonth), e.g. 6 for summer grass
DOOR_INDEX = 0  # --door: which building door, lowest first (an open home's greeting message box holds Doom until closed)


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
    door = "0, 0, 0, 0, 0"  # five values: the probe indexes all five, and ZScript checks constant indexes
    if group:
        cache = os.path.join(data, "cache")
        town = next((os.path.join(cache, f) for f in (f"T{group:05d}W.ddt", f"T{group:05d}.ddt") if os.path.exists(os.path.join(cache, f))), None)
        if not town:
            sys.exit(f"no town file for {group} in {cache}")
        doors = [d for d in ddt_doors(town) if d[0] == door_type]
        if not doors:
            sys.exit(f"{town}: no door of type {door_type}")
        doors.sort(key=lambda d: float(d[5]))  # the lowest first: ruins also have door planes on upper floors
        keys = list(dict.fromkeys(d[1] for d in doors))  # one door per building
        d = next(x for x in doors if x[1] == keys[min(DOOR_INDEX, len(keys) - 1)]) if door_type == "0" else doors[0]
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
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+logfile", "console.log", "+dd_footstep_log", "1",
          "-ddqa", run]  # the QA channel, only for dd_qa_closeui: an open home's greeting box holds Doom until closed
    df = ["-dfbridgelog", os.path.join(run, "df.log"), "-dfsynctest", os.path.join(GAME, "DAGGER"), "-screen-fullscreen", "0",
          "-screen-width", "640", "-screen-height", "360"]
    if MONTH is not None:
        df += ["-dfsyncmonth", str(MONTH)]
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
    reason, end, closes = "timeout", time.time() + timeout + 3, 0
    while time.time() < end:
        log = open(console, errors="replace").read() if os.path.exists(console) else ""
        if "DDTRANSITION enter-building" in log and "FSTEST inside" not in log and closes < 20:
            closes += 1  # close Daggerfall's greeting box (a click or key in play), every 2 s until inside
            with open(os.path.join(run, "inbox.txt"), "a") as f:
                f.write(f"c{closes} con dd_qa_closeui\n")
            time.sleep(1.5)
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
    # Phases, steps and positions in the console's own order (maptime restarts on a new map, so tics cannot be compared).
    console = os.path.join(run, "log-console-log.txt")
    order = open(console, errors="replace").read().splitlines() if os.path.exists(console) else []
    for l in order:
        if (l.startswith("FSTEST") and " begin " not in l and " end " not in l) or "DDSTEP ground" in l:
            print("   ", l.strip())
    phases, cur = [], None
    for l in order:
        m = re.match(r"FSTEST (\S+) (begin|end) tic=(\d+) moved=([\d.]+) flags=(\d+) map=(\S+)", l)
        if m and m[2] == "begin":
            cur = {"name": m[1], "t0": int(m[3]), "steps": [], "length": 0.0, "last": None}
            continue
        if m and m[2] == "end" and cur and cur["name"] == m[1]:
            cur.update(tic=int(m[3]), flags=m[5], map=m[6])
            phases.append(cur)
            cur = None
            continue
        if not cur:
            continue
        s = re.search(r"DDSTEP step (.+?) clip (\d+) volume ([\d.]+) tic (\d+)", l)
        if s:
            cur["steps"].append((int(s[4]), s[1], int(s[2]), float(s[3])))
        elif l.startswith("FSPOS"):
            x, y = map(float, l.split()[1:3])
            if cur["last"] is not None:
                d = ((x - cur["last"][0]) ** 2 + (y - cur["last"][1]) ** 2) ** 0.5
                if d < 256:
                    cur["length"] += d
            cur["last"] = (x, y)
    for ph in phases:
        name, t0, tic, length, got = ph["name"], ph["t0"], ph["tic"], ph["length"], ph["steps"]
        m = {5: ph["flags"], 6: ph["map"]}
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
    ap.add_argument("--door", type=int, default=0)
    ap.add_argument("--month", type=int)
    a = ap.parse_args()
    global DOOR_INDEX, MONTH
    DOOR_INDEX, MONTH = a.door, a.month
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
