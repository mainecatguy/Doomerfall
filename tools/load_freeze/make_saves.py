"""Makes fresh paired saves (building, outdoor, dungeon) on the current build, for run_interior_load.py.

usage: make_saves.py [--building <space id>] [--exit]

--exit (saves_exit.zs): after the building, out again through its exit door; the town autosave made on the way out is
copied as exit.zds (a fourth committed autosave). Give it a building that does not greet (open homes and shops open a
message box that pauses Doom inside): in town 7154, --building 8325709 (a temple).

Saves made by an older converter no longer load once the converter changes ("Savegame is from a different level"),
so the load tests need saves made by the build under test. Town start (-dfsynctest, +map DDT07154), both real games
on quiet_run's private desktop, harness saves.zs: into Privateer's Hold, out again, into a building. Each map change
autosaves. Daggerfall gets -dfloadprobe -dfloadprobequest, so every save carries the running test quest LPTEST01 (a
chain of quest clocks, DoomerfallLoadProbeTest.cs) and run_interior_load.py can check that its timers run after a load. The committed autosaves are copied to <review>/saves as building.zds, outdoor.zds and dungeon.zds.
INTERIORLOAD_REVIEW names the review copy, as for run_interior_load.py.
"""
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "interior_load"))
import run_interior_load as il  # noqa: E402  (paths, mods and the review copy)

GROUP = 7154
TIMEOUT = 210  # --exit adds the walk out of the building (the run ends at LFDONE either way)


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def doors(building):
    lines = lumps(il.REVIEW / "data" / "cache" / f"T{GROUP:05d}.ddt")["DDDOORS"].decode().split("\n")
    rows = [l.split() for l in lines if l.strip()]
    dungeon = next(r for r in rows if r[0] == "1")
    house = next(r for r in rows if r[0] == "0" and (building is None or r[1] == str(building)))
    return house, dungeon


def main():
    args = sys.argv[1:]
    building = int(args[args.index("--building") + 1]) if "--building" in args else None
    leave = "--exit" in args
    house, dungeon = doors(building)
    print("building", house[1], "dungeon", dungeon[1])
    run = il.REVIEW / "make-saves"
    shutil.rmtree(run, ignore_errors=True)
    (run / "saves").mkdir(parents=True)
    text = (HERE / ("saves_exit.zs" if leave else "saves.zs")).read_text()
    text = text.replace("@BUILDING@", ", ".join(house[3:8])).replace("@DUNGEON@", ", ".join(dungeon[3:8]))
    harness = run / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "%s" }\n' % ("LFSavesExit" if leave else "LFSaves"))
    uz_log, df_log, console = run / "uz.log", run / "df.log", run / "log-console.txt"
    uz = ["-noactivate", "-nosound", "-config", str(run / "uz.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log),
          "-noautoload", "-skill", "3", "-ddtowncache", str(il.REVIEW / "data" / "cache"),
          "-ddconverter", str(il.REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(il.GAME / "DAGGER" / "ARENA2"),
          "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
    df = ["-dfbridgelog", str(df_log), "-dfloadprobe", "-dfloadprobequest", "-dfsynctest", str(il.GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, il.QUIET, "--timeout", str(TIMEOUT), "--", str(il.REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(il.REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(il.REVIEW / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(il.GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    mods = [il.MODS / n for n in il.DRLA] + [il.REVIEW / "data" / n for n in il.DATA]
    mods += [il.REVIEW / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3")] + [harness]
    for mod in mods:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + TIMEOUT + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(1)
        log = il.read(console)
        committed = len(re.findall(r"save \d+: .*autosave committed", il.read(uz_log)))
        if "LFDONE" in log or committed >= (4 if leave else 3) or any(k in log for k in il.FATAL):
            time.sleep(2)
            break
    if proc.poll() is None:  # Only this run's own process tree.
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    log, bridge = il.read(console), il.read(uz_log)
    print("\n".join(re.findall(r"\bLF(?:STEP|DONE|EXIT) .*", log)))
    committed = set(re.findall(r"save (\d+): .*autosave committed", bridge))
    found = [(m.rstrip(","), f) for n, m, f in re.findall(r"save (\d+): Doom frozen at tic \d+, map (\S+), .*file (auto\d+\.zds)", bridge) if n in committed]
    print("committed autosaves:", found)
    out = il.REVIEW / "saves"
    out.mkdir(exist_ok=True)
    kinds = []
    for m, f in found:
        kind = "dungeon" if m.upper() == "MAP01" else "building" if m.upper().startswith("DDS") else "outdoor"
        if kind not in kinds:
            kinds.append(kind)
            shutil.copy2(run / "saves" / f, out / f"{kind}.zds")
            print(f"{kind}.zds <- {f} ({m})")
    if leave:  # the fourth autosave: the town again, reached through the building's exit door
        if len(found) < 4 or not found[3][0].upper().startswith("DDT"):
            sys.exit("no town autosave after leaving the building")
        shutil.copy2(run / "saves" / found[3][1], out / "exit.zds")
        print(f"exit.zds <- {found[3][1]} ({found[3][0]})")
    missing = {"building", "outdoor", "dungeon"} - set(kinds)
    if missing:
        sys.exit(f"missing saves: {sorted(missing)}")


if __name__ == "__main__":
    main()
