"""Enters dungeons through their real town doors with both real games, minimized, and walks back out.

Usage: run_entries.py --uzdoom EXE --kit DIR --data DIR --converter EXE --out DIR GROUP[:runtime] ...
GROUP is a location group (ddruntime.groups.tsv) whose map has a dungeon door. ":runtime" leaves the dungeon out of the
cache, so the running game converts it on the door press; otherwise it is converted ahead of time, as a cached dungeon.
--kit is an installed play folder (launcher, dfu, doomerfall.pk3, dfitems.pk3, data/overworld.pk3). --data holds this
checkout's ddruntime.pk3 and privateershold.wad, _mesh.pk3, _doors.pk3. Logs stay under --out, outside the repository.
--each-dungeon tests every dungeon a group's map has a door to (some maps hold two dungeon locations), each through its
lowest door; otherwise only the lowest dungeon door of the map is used.
--chain goes through all of them in one session instead (the first one twice, as always), and also requires each entry
to put Daggerfall at the door Doom used, in the dungeon Doom named, and different dungeons to stay different in both games.
Passes when every run reaches the dungeon in both games, comes back out, and no "not available yet" message appears.
"""
import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
HARNESS = Path(__file__).resolve().parents[1] / "overworld" / "door_harness.zs"
FATAL = ("FATAL", "VM execution aborted", "Script error", "Execution could not continue")
DUNGEON_GROUP = 30000000


def ddt_lumps(path):
    data = path.read_bytes()
    count, at, heads, lumps = struct.unpack("<i", data[4:8])[0], 8, [], {}
    for _ in range(count):
        heads.append((data[at:at + 8].rstrip(b"\0").decode(), *struct.unpack("<II", data[at + 8:at + 16])))
        at += 16
    for name, raw, packed in heads:
        lumps[name] = zlib.decompress(data[at:at + packed]) if packed else b""
        at += packed
    return lumps


def convert(exe, group, ddt, work, winter=False):
    r = subprocess.run([str(exe), "--group", str(group), "--ddt", str(ddt), "--out", str(work), "--arena2", str(GAME / "DAGGER" / "ARENA2")] + (["--winter"] * winter),
                       capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
    if r.returncode != 0 or not ddt.exists():
        sys.exit(f"conversion of group {group} failed: {(r.stdout + r.stderr)[-400:]}")


def same_place(dft, map_id):
    """Daggerfall arrived in Doom's dungeon: its GPS is at the door Doom named, and neither game reported a disagreement."""
    asked = re.search(r"transition 1: door found", dft) and re.search(r"transition 1: Daggerfall is in dungeon .*, target (-?\d+), .*gps (\d+),(\d+)", dft)
    # Every way out lies within half a map pixel of where that visit went in (two dungeons of one map can be further apart).
    near, door = True, None
    for kind, x, z in re.findall(r"Daggerfall is in (dungeon|exterior)\b.*gps (\d+),(\d+)", dft):
        if kind == "dungeon":
            door = (int(x), int(z))
        elif door:
            near = near and abs(int(x) - door[0]) <= 16384 and abs(int(z) - door[1]) <= 16384
    return bool(asked and int(asked[1]) == map_id and near and "games disagree" not in dft and "error: transition" not in dft)


def at_door(dft, uzt):
    door = re.search(r"transition 1: action 3, door ([\d.]+),([\d.]+)", uzt)
    gps = re.search(r"transition 1: Daggerfall is in dungeon .*gps (\d+),(\d+)", dft)
    return bool(door and gps and abs(float(door[1]) - int(gps[1])) <= 4 and abs(float(door[2]) - int(gps[2])) <= 4)


def dungeon_exit(args, cache, group, mode, map_id):
    """Puts the dungeon in the cache (or leaves it out, for a runtime conversion) and returns its first exit."""
    dgroup = DUNGEON_GROUP + (map_id & 0xFFFFF)
    dddt = cache / f"T{dgroup:05d}.ddt"
    scratch = args.out / "work" / f"T{dgroup}.ddt"
    prebuilt = group == 7154  # Privateer's Hold comes from its packages, as in the play build
    if not prebuilt and not scratch.exists():
        convert(args.converter, dgroup, scratch, args.out / "work" / f"T{dgroup}")
    if not prebuilt and mode != "runtime":
        shutil.copy2(scratch, dddt)
    elif dddt.exists():
        dddt.unlink()  # the game converts it on the door press
    if prebuilt:
        import zipfile
        with zipfile.ZipFile(args.data / "privateershold_doors.pk3") as z:
            info = z.read("DDDUNGN").decode()
    else:
        info = ddt_lumps(scratch)["DDDUNGN"].decode()
    return [l.split()[1:] for l in info.splitlines() if l.startswith("exit ")][:1]


def every_entry(dft, uzt):
    """Each dungeon entry Doom made: Daggerfall found the door and entered within 4 units of Doom's door with Doom's
    target, each target gives one Daggerfall dungeon, and different targets different ones. Returns (ok, summary)."""
    names, bad = {}, []
    entries = re.findall(r"transition (\d+): action 3, door ([\d.]+),([\d.]+), target (-?\d+)", uzt)
    for seq, x, z, target in entries:
        found = re.search(rf"transition {seq}: door found in ", dft)
        inside = re.search(rf"transition {seq}: Daggerfall is in dungeon (.*), target (-?\d+), .*gps (\d+),(\d+)", dft)
        if not (found and inside and inside[2] == target and abs(float(x) - int(inside[3])) <= 4 and abs(float(z) - int(inside[4])) <= 4):
            bad.append(seq)
            continue
        names.setdefault(target, set()).add(inside[1])
    distinct = all(len(v) == 1 for v in names.values()) and len({min(v) for v in names.values()}) == len(names)
    summary = f"entries {len(entries)}, bad {bad}, dungeons " + "; ".join(f"{t}={'/'.join(sorted(v))}" for t, v in sorted(names.items()))
    return bool(entries) and not bad and distinct, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--uzdoom", required=True)
    ap.add_argument("--kit", type=Path, required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--converter", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--timeout", type=int, default=75)
    ap.add_argument("--dfu-flag", action="append", default=[], help="one more Daggerfall argument (repeatable), such as -dfarealevel")
    ap.add_argument("--uz-flag", action="append", default=[], help="one more UZDoom argument (repeatable), such as -ddloadingtest")
    ap.add_argument("--mod", action="append", default=[], type=Path, help="one more mod after the harness (repeatable), such as the kit's doomerfall.pk3 for the planner's army")
    ap.add_argument("--clear", action="store_true", help="kill every monster on the first arrival, so the second entry is a cleared dungeon's re-entry")
    ap.add_argument("--repeat", type=int, default=1, help="enter each target this many times, each run in its own run-<group>-NN folder")
    ap.add_argument("--hold", type=int, default=0, help="end each run this many tics after the arrival instead of walking back out")
    ap.add_argument("--grid-shape", action="store_true", help="the grid fallback instead of exact-shape dungeon collision, as play-grid.bat (sets DD_GRID_SHAPE for the games and the converter)")
    ap.add_argument("--chain", action="store_true", help="with --each-dungeon: one session goes through every dungeon door of the map in turn")
    ap.add_argument("--each-dungeon", action="store_true", help="enter every dungeon the map has a door to, not only the lowest door's")
    ap.add_argument("targets", nargs="+")
    args = ap.parse_args()
    args.grid_shape = args.grid_shape or os.environ.get("DD_GRID_SHAPE") == "1"
    os.environ["DD_GRID_SHAPE"] = "1" if args.grid_shape else "0"  # inherited by the converter steps, the launcher, UZDoom and its converter
    cache = args.out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    results = []
    plan = []
    for target in args.targets:
        group = int(target.partition(":")[0])
        # The test character's date is in winter, so the game reads the town's winter file (dd_towncache.cpp FileFor).
        town = cache / f"T{group:05d}W.ddt"
        if not town.exists():
            convert(args.converter, group, town, args.out / "work" / f"T{group}", winter=True)
        doors = [l.split() for l in ddt_lumps(town)["DDDOORS"].decode().splitlines() if l.strip()]
        dungeon_doors = [d for d in doors if d[0] == "1"]
        if not dungeon_doors:
            sys.exit(f"group {group} has no dungeon door")
        chosen = [min(dungeon_doors, key=lambda d: float(d[5]))]  # the lowest: some ruins also have door planes on upper floors
        if args.each_dungeon:
            chosen = [min((d for d in dungeon_doors if d[1] == t), key=lambda d: float(d[5])) for t in sorted({d[1] for d in dungeon_doors})]
            print(f"group {group}: dungeon doors {len(dungeon_doors)}, dungeons {', '.join(d[1] for d in chosen)}")
        plan += [(target, chosen, False)] if args.chain else [(target, [door], len(chosen) > 1) for door in chosen]
    for (target, legs, several), attempt in [(p, n) for p in plan for n in range(1, args.repeat + 1)]:
        group, _, mode = target.partition(":")
        group = int(group)
        exits = []
        for door in legs:
            exits += dungeon_exit(args, cache, group, mode, int(door[1]))
        door = legs[0]
        map_id = int(door[1])

        run = args.out / f"run-{group}{'-chain' if len(legs) > 1 else ''}{f'-{map_id}' if several else ''}{'-runtime' if mode == 'runtime' else ''}{f'-{attempt:02d}' if args.repeat > 1 else ''}"
        shutil.rmtree(run, ignore_errors=True)
        (run / "saves").mkdir(parents=True)
        text = HARNESS.read_text()
        text = text.replace("@DOORS@", ", ".join(v for d in legs for v in d[3:8])).replace("@EXITS@", ", ".join(v for e in exits for v in e) or "0, 0, 0, 0, 0")
        if len(legs) > 1:  # each leg walks to its own dungeon's exit
            old = "if (EXITS.Size() >= FIELDS)\n\t\t\t\t{\n\t\t\t\t\tp.SetOrigin((EXITS[0] + EXITS[3] * 40, EXITS[1] + EXITS[4] * 40, EXITS[2]), false);\n\t\t\t\t\tp.angle = atan2(-EXITS[4], -EXITS[3]);"
            assert old in text
            text = text.replace(old, "int e = st.leg * FIELDS;\n\t\t\t\tif (EXITS.Size() >= e + FIELDS)\n\t\t\t\t{\n\t\t\t\t\tp.SetOrigin((EXITS[e] + EXITS[e + 3] * 40, EXITS[e + 1] + EXITS[e + 4] * 40, EXITS[e + 2]), false);\n\t\t\t\t\tp.angle = atan2(-EXITS[e + 4], -EXITS[e + 3]);")
        if args.hold:
            text = text.replace('"@MODE@"', '"shot"').replace("st.timer > 330", f"st.timer > {args.hold}")
        text = text.replace("@MODE@", "route").replace("const LIMIT = 35 * 14;", "const LIMIT = 35 * 90;")  # a runtime conversion took 7-47 s, depending on machine load
        text = text.replace("if (inside || level.maptime < 4) break;", 'if (inside || level.maptime < 4 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) break;')
        if args.clear:
            kill_one = "{ a.DamageMobj(null, null, 100000, 'None'); st.killed = 1; break; }"
            assert kill_one in text
            text = text.replace('if (level.MapName ~== "MAP01")', "if (true)").replace(kill_one, "{ a.DamageMobj(null, null, 100000, 'None'); st.killed++; }")
            text = text.replace('Actor.Spawn("Shell", p.pos + (Actor.AngleToVector(p.angle, 24), 0));',
                                'Actor.Spawn("Shell", p.pos + (Actor.AngleToVector(p.angle, 24), 0)); Console.Printf("DTCLEAR before monsters=%d", CountMonsters(true));')
            text = text.replace("if (st.leg == 0 && st.visits == 1)\n", 'if (st.leg == 0 && st.visits == 0) Console.Printf("DTCLEAR killed=%d left=%d", st.killed, CountMonsters(true));\n\t\t\t\tif (st.leg == 0 && st.visits == 1)\n', 1)
        import zipfile
        with zipfile.ZipFile(run / "harness.pk3", "w") as z:
            z.writestr("zscript.txt", text)
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "DTHarness" }\n')
        console, df_log = run / "log-console.txt", run / "df.log"
        uz = ["-config", str(run / "uz.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(run / "uz.log"), "-ddtowncache", str(cache),
              "-ddconverter", str(args.converter), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-noautoload", "-skill", "3",
              "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
              "+vid_lowerinbackground", "0", "+map", f"DDT{group:05d}"]
        uz += args.uz_flag
        df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
        df += args.dfu_flag
        command = [sys.executable, QUIET, "--timeout", str(args.timeout), "--", str(args.kit / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
                   "--uzdoom", args.uzdoom, "--dfu", str(args.kit / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
                   "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
        ph_wad = args.data / "privateershold.wad"
        if args.grid_shape:
            ph_wad = args.data / "grid" / "privateershold.wad"  # as play-grid.bat
        for mod in (args.data / "ddruntime.pk3", args.kit / "data" / "overworld.pk3", ph_wad, args.data / "privateershold_mesh.pk3",
                    args.data / "privateershold_doors.pk3", run / "harness.pk3", *args.mod):
            command += ["--mod", str(mod)]
        for a in uz:
            command += ["--uzdoom-arg", a]
        for a in df:
            command += ["--dfu-arg", a]
        proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        reason, end = "timeout", time.time() + args.timeout + 3
        while time.time() < end:
            if proc.poll() is not None:
                reason = "exited"
                break
            time.sleep(0.25)
            log = console.read_text(errors="replace") if console.exists() else ""
            if any(k in log for k in FATAL):
                reason = "fatal"
                break
            if "DTDONE" in log:
                reason = "finished"
                time.sleep(2.5)
                break
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
        log = console.read_text(errors="replace") if console.exists() else ""
        dft = df_log.read_text(errors="replace") if df_log.exists() else ""
        arrive = [l for l in log.splitlines() if l.startswith("DTARRIVE")]
        df_in = [l for l in dft.splitlines() if "Daggerfall is in dungeon" in l]
        df_out = [l for l in dft.splitlines() if "Daggerfall is in exterior" in l]
        refused = "not available yet" in log
        returned = bool(args.hold and "DTDONE shot" in log) or "DTRETURN" in log or "DTDONE done" in log
        ok = bool(reason == "finished" and arrive and df_in and returned and not refused and "DTFAIL" not in log)
        uzt = (run / "uz.log").read_text(errors="replace") if (run / "uz.log").exists() else ""
        chained, summary = every_entry(dft, uzt)  # every entry, re-entries included, went where Doom went
        placed = same_place(dft, map_id) and at_door(dft, uzt) and chained
        if len(legs) > 1:
            doom_maps = {re.search(r"map=(\S+)", l)[1] for l in arrive}
            placed = placed and chained and len(doom_maps) == len(legs) and len(arrive) == len(legs) + 1
            print(f"    {summary}; Doom arrivals {len(arrive)} in {sorted(doom_maps)}")
        ok = ok and placed
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} group {group} dungeon {'+'.join(d[1] for d in legs)} ({'prebuilt' if group == 7154 else mode or 'cached'}): stopped {reason}, refused {refused}, Daggerfall at the door {placed}")
        for l in arrive[:1] + df_in[:1] + df_out[-1:] + [l for l in log.splitlines() if l.startswith(("DTFAIL", "DTDONE", "DTRETURN", "DTCLEAR", "DTPERSIST")) or any(k in l for k in FATAL)][:8]:
            print("   ", l[:200])
    print(f"{sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
