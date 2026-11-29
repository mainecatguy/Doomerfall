"""Tests punch and kick fatigue in a paired run with both real games on quiet_run's private desktop.

usage: drlafatigue.py assemble | run | check
assemble: copies this worktree's builds (build_native.py and a Unity build) and the batch 18 stage's data into the review
folder, and writes play.bat.
run: in the town by Privateer's Hold with DRLA. harness.zs punches, uppercuts and kicks; DoomerfallFistFatigueTest.cs
(-dffisttest) logs fatigue, saves, loads and drives the character to exhaustion. The summary compares each charge.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, the fist punching there, and -norun.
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
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\drla-fist-fatigue")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch18-stage")  # Data, converter, cache, item package, SDL dlls.
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", SOURCE / "uzdoom"), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log", "PortableAppdata"))
    built = BUILD / "hitboxcheck" / "Release"  # this worktree's engine and its packages over the stage's copy
    for f in [built / "uzdoom.exe", *built.glob("*.pk3")]:
        shutil.copy2(f, REVIEW / "uzdoom" / f.name)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / "poisonrules-bridge" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    for dll in (REVIEW / "uzdoom").glob("doomerfall_bridge.dll"):
        shutil.copy2(BUILD / "poisonrules-bridge" / "Release" / dll.name, dll)
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    if not (REVIEW / "data").exists():
        shutil.copytree(SOURCE / "data", REVIEW / "data", ignore=shutil.ignore_patterns("work"))
    shutil.copy2(BUILD / "poisonrules-launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    for extra, name in (([], "doomerfall.pk3"), (["--drla"], "doomerfall-drla.pk3")):
        subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), *extra, str(REVIEW / name)])
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    mods = " ".join(f'--mod "{MODS / n}"' for n in DRLA)
    data = " ".join(f'--mod "%HERE%data\\{n}"' for n in DATA)
    dagger = GAME / "DAGGER"
    keys = (("p", "df_character"), ("i", "df_inventory"), ("z", "df_rest"), ("y", "df_status"))
    binds = " ".join(f'--uzdoom-arg +bind --uzdoom-arg {k} --uzdoom-arg "netevent {e}"' for k, e in keys)
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Punch and kick spend Daggerfall fatigue. Starts in the town outside Privateer's Hold with DRLA and a test character.\r\n"
        "rem Press 1 for the fist. Fire punches, alt-fire kicks. P opens the character sheet (Fatigue), Z rests.\r\n"
        "rem A punch costs 0.04 fatigue (25 punches = 1 point), an uppercut 0.2, a kick 0.4. The DRLA stamina bar is gone.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
        "set BINDS=\r\n"
        f"if not exist \"%HERE%play\\uzdoom.ini\" set BINDS={binds}\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" --iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {mods} {data} "
        "--mod \"%HERE%dfitems.pk3\" --mod \"%HERE%doomerfall.pk3\" --mod \"%HERE%doomerfall-drla.pk3\" --uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
        "--uzdoom-arg -config --uzdoom-arg \"%HERE%play\\uzdoom.ini\" --uzdoom-arg -savedir --uzdoom-arg \"%HERE%play\\saves\" --uzdoom-arg -dfbridgelog --uzdoom-arg \"%HERE%play\\uz.log\" "
        "--uzdoom-arg -ddtowncache --uzdoom-arg \"%HERE%data\\cache\" --uzdoom-arg -ddconverter --uzdoom-arg \"%HERE%data\\converter\\DungeonConverter.exe\" "
        f"--uzdoom-arg -ddarena2 --uzdoom-arg \"{dagger}\\ARENA2\" --uzdoom-arg -skill --uzdoom-arg 3 --uzdoom-arg +map --uzdoom-arg DDT{GROUP:05d} --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 --uzdoom-arg +i_pauseinbackground --uzdoom-arg 0 "
        f"--dfu-arg -dfbridgelog --dfu-arg \"%HERE%play\\df.log\" --dfu-arg -dfsynctest --dfu-arg \"{dagger}\" "
        "--dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800 %BINDS%\r\n",
        newline="")


def run():
    d = REVIEW / "run"
    d.mkdir(parents=True, exist_ok=True)
    uz_log, df_log, console, launcher, test = d / "uz.log", d / "df.log", d / "log-fist.txt", d / "launcher.log", d / "fist-test.log"
    for path in (uz_log, df_log, console, launcher, test):
        path.unlink(missing_ok=True)
    shutil.rmtree(REVIEW / "dfu" / "PortableAppdata" / "Saves", ignore_errors=True)
    harness = d / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FFHarness" }\n')
    uz = ["-noactivate", "-config", str(d / "uz.ini"), "-savedir", str(d / "saves"), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", "fist", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dffisttest", str(test), "-dftownhour", "12",
          "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    command = [sys.executable, QUIET, "--timeout", "330", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(d), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3", harness]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 320
    while time.time() < end and proc.poll() is None:
        if "FFDONE" in read(test) or any(k in read(console) for k in FATAL):
            time.sleep(3)
            break
        time.sleep(1)
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    summary(d)


def summary(d):
    for line in read(d / "log-fist.txt").splitlines():
        if line.startswith("FFH") or "Script error" in line or any(k in line for k in FATAL):
            print("uz", line[:200])
    print(read(d / "fist-test.log"))
    sent = [int(m) for m in re.findall(r"fistfatigue: sent (\d+) stamina", read(d / "uz.log"))]
    rows = [tuple(map(int, m)) for m in re.findall(r"fistfatigue: (\d+) stamina, (\d+) units, fatigue (-?\d+) -> (-?\d+), remainder (\d+)/25", read(d / "df.log"))]
    print(f"Doom sent {len(sent)} events, {sum(sent)} stamina; by size " + str({s: sent.count(s) for s in sorted(set(sent))}))
    print(f"Daggerfall charged {len(rows)} events, {sum(r[0] for r in rows)} stamina, {sum(r[1] for r in rows)} units "
          f"({sum(r[1] for r in rows) / 64:.4f} points); expected {sum(r[0] for r in rows) * 64 / 25:.2f} units")
    for size in sorted({r[0] for r in rows}):
        units = [r[1] for r in rows if r[0] == size]
        print(f"  {size:>2} stamina: {len(units)} moves, mean {sum(units) / len(units) / 64:.5f} points (rule {size / 25:.2f})")
    wrong = [r for r in rows if r[2] - r[3] != min(r[1], r[2])]
    print("charges where fatigue did not drop by the units:", wrong[:5])
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds), kinds[:6])


def check():
    runs = REVIEW / "run-check"
    runs.mkdir(parents=True, exist_ok=True)
    drla = [str(MODS / n) for n in DRLA]
    ours = [str(REVIEW / "doomerfall.pk3"), str(REVIEW / "doomerfall-drla.pk3")]
    # "drlamod" also loads Doomerfall's packages, still with no bridge.
    for label, mods, extra in (("stock", [], []), ("drla", drla, []), ("drlamod", drla, ours)):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        files = [*mods, *extra]
        fist = "use RLFist" if mods else "use Fist"
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"check-{label}.ini"), "-nosound", "-noautoload", "-skill", "3", *(["-file", *files] if files else []), "+logfile", f"check-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                   "+screenshot_dir", str(runs), "+map", "E1M1",
                   f"+wait 35;{fist};wait 35;+altattack;wait 70;-altattack;wait 35;screenshot {runs / (label + '.png')};wait 10;printinv;wait 10;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lines = read(log).splitlines()
        print(label, "exit", code, "| lines", len(lines), "| E1M1", any("E1M1" in l for l in lines),
              "| bridge lines", sum("bridge" in l.lower() for l in lines), "| fistfatigue lines", sum("fistfatigue" in l or "dff_stamina" in l for l in lines),
              "| RLStamina", [l.strip() for l in lines if "RLStamina" in l],
              "| script errors", sum("Script error" in l for l in lines), "| fatal", sum(any(k in l for k in FATAL) for l in lines))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-stdout"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


{"assemble": assemble, "run": run, "check": check, "summary": lambda: summary(REVIEW / "run")}[sys.argv[1]]()
