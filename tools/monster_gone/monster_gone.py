"""Monster gone test: a Daggerfall monster whose corpse is destroyed must not come back (Doom only, no bridge).

usage: monster_gone.py run NAME [--uz PATH_TO_UZDOOM_EXE]

Goes into Privateer's Hold from its town, kills one monster, destroys every corpse, leaves and goes back in (gone.zs).
Without a bridge only the world table's tombstone can keep it away. Uses the bugfix lane's assembled data folder
(review/quest-move-fail/data, never written) and this lane's UZDoom build unless --uz names another binary.
"""
import re
import subprocess
import sys
import time
import zipfile
import zlib
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANE = Path(r"D:\dev\DoomDaggerfall-loop\review\quest-move-fail")
DATA = LANE / "data"
RUNS = Path(r"D:\dev\DoomDaggerfall-loop\review\monster-gone\run")
UZ = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-dungeonrt\Release\uzdoom.exe")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt, line")


def ddt_lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def run(name, uz):
    RUNS.mkdir(parents=True, exist_ok=True)
    door = next(l.split() for l in ddt_lumps(DATA / "cache" / "T07154.ddt")["DDDOORS"].decode().splitlines() if l.startswith("1 187853213"))
    with zipfile.ZipFile(DATA / "privateershold_doors.pk3") as z:
        exit_row = next(l.split()[1:6] for l in z.read("DDDUNGN").decode().splitlines() if l.startswith("exit"))
    harness = RUNS / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "gone.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])).replace("@EXIT@", ", ".join(exit_row)))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "MGRoute" }\n')
    console = RUNS / f"log-{name}.txt"
    console.unlink(missing_ok=True)
    mods = [DATA / n for n in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")]
    mods += [LANE / "dfitems.pk3", LANE / "doomerfall.pk3", harness]
    args = ["-iwad", str(GAME / "wads" / "DOOM2.WAD"), "-config", str(RUNS / f"{name}.ini"), "-ddmontest", "-noautoload",
            "-ddtowncache", str(DATA / "cache"), "-ddconverter", str(DATA / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
            "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
            "+map", "DDT07154", "-file"] + [str(m) for m in mods]
    timeout = 120
    proc = subprocess.Popen([sys.executable, QUIET, "--timeout", str(timeout), "--cwd", str(RUNS), "--", str(uz)] + args,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    body = ""
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = console.read_text(errors="replace") if console.exists() else ""
        if "MGDONE" in body:
            reason = "route finished"
            time.sleep(1)
            break
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    body = console.read_text(errors="replace") if console.exists() else ""
    for line in body.splitlines():
        if re.match(r"MG[A-Z]* ", line) or re.match(r"DDTM monster|DDMON test kill|DDENC spawned|DDTM place", line) or any(k in line for k in FATAL):
            print(line[:200])


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "run":
        sys.exit(__doc__)
    uz = Path(sys.argv[sys.argv.index("--uz") + 1]) if "--uz" in sys.argv else UZ
    run(sys.argv[2], uz)
