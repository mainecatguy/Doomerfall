"""In-game check of the compact death and pile records with the owner's save41 (only copied, never changed).

usage: ingame.py assemble | run NAME old|new SAVE.zds | report NAME... | sizes SAVE.zds
assemble: review\\compact-ledgers from review\\bridge-noloss (UZDoom, launcher, bridge DLL and data built from this
          branch's bridge header), with its Daggerfall Unity as dfu-old (before this change) and this worktree's
          build copied over it as dfu-new.
run:      paired games, minimized, load a fresh copy of SAVE.zds (-loadgame), wait for both sides to settle, autosave
          (ingame.zs), and quit. NAME-df.log has Daggerfall's ledger lines; the autosave is kept as NAME.zds.
report:   per run, the ledger and pile lines that must match between runs (counts, each restored pile, each drop).
sizes:    the Doomerfall ledger files' sizes inside a save bundle.
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\bridge-noloss")
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\compact-ledgers")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
TIMEOUT = 100
KEEP = re.compile(r"(items: ledger restored|monsters: ledger restored|items: restored|items: list|monsters: drop for|ERROR|Exception)")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data", "dfu-old", "dfu-new"):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
    shutil.copytree(SOURCE / "uzdoom", REVIEW / "uzdoom")
    shutil.copytree(SOURCE / "data", REVIEW / "data")
    for name in ("doomerfall-launcher.exe", "dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    ignore = shutil.ignore_patterns("*.log", "stock-harness")
    shutil.copytree(SOURCE / "dfu", REVIEW / "dfu-old", ignore=ignore)
    shutil.copytree(SOURCE / "dfu", REVIEW / "dfu-new", ignore=ignore)
    build = REPO / "daggerfall-unity-master" / "Builds" / "Windows64"
    shutil.copytree(build, REVIEW / "dfu-new", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "doomerfall_bridge.dll"))
    print("assembled", REVIEW)


def run(name, which, save):
    runs = REVIEW / "run"
    saves = runs / name
    if saves.exists():
        shutil.rmtree(saves)
    saves.mkdir(parents=True)
    shutil.copy2(save, saves / "start.zds")   # a fresh copy each run; the source is only read
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    harness = runs / "ingame_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "ingame.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "CLHarness" }\n')
    data = REVIEW / "data"
    uz = ["-noactivate", "-dfflow", "-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", f"log-{name}.txt", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "-loadgame", "start.zds", "-file", str(harness)]
    df = ["-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", str(TIMEOUT), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / f"dfu-{which}" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + TIMEOUT + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        body = read(console)
        if "CLDONE" in body:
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
    for line in read(console).splitlines():
        if line.startswith("CL") or any(k in line for k in FATAL):
            print(" ", line[:200])
    autos = sorted(saves.glob("auto*.zds"), key=lambda p: p.stat().st_mtime)
    if autos:
        shutil.copy2(autos[-1], runs / f"{name}.zds")
        print("kept", autos[-1].name, "as", f"{name}.zds")
        sizes(runs / f"{name}.zds")
    for line in read(df_log).splitlines():
        if "ledger written" in line:
            print("  df", line[:220])


def lines(name):
    out = []
    for line in read(REVIEW / "run" / f"{name}-df.log").splitlines():
        m = KEEP.search(line)
        if m:
            out.append(line[m.start():])
    return out


def report(names):
    sets = {n: lines(n) for n in names}
    for n, body in sets.items():
        print(f"{n}: {len(body)} lines")
        for line in body[:12]:
            print("   ", line[:200])
    first = names[0]
    for n in names[1:]:
        same = sorted(sets[n]) == sorted(sets[first])
        print(f"{n} vs {first}: {'SAME' if same else 'DIFFERENT'}")
        if not same:
            a, b = set(sets[first]), set(sets[n])
            for line in sorted(a - b)[:10]:
                print("   only", first, line[:200])
            for line in sorted(b - a)[:10]:
                print("   only", n, line[:200])


def sizes(path):
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.filename.endswith(("DoomerfallItems.json", "DoomerfallMonsters.json")):
                print(f"  {Path(path).name}: {info.filename.split('/')[-1]} {info.file_size:,} bytes ({info.compress_size:,} zipped)")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "assemble":
        assemble()
    elif command == "run":
        run(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
    elif command == "report":
        report(sys.argv[2:])
    elif command == "sizes":
        sizes(Path(sys.argv[2]))
    else:
        print(__doc__)
