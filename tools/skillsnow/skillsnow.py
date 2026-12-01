"""Skills rise the moment they are earned, the level waits for rest: a -dfflow session loaded from a save, as the owner plays.

usage: skillsnow.py assemble | run | check
assemble: copies UZDoom, the launcher, dfitems.pk3 and the stage data from the perkpopups review folder (no engine change in
  this lane), this worktree's Daggerfall Unity build (Builds/Windows64), builds the Doomerfall packages from this worktree,
  and writes play.bat (a normal flow session, no test flags) into the review folder.
run: both games with -dfflow and DRLA. Doom's console loads the find-NPC stage's save 20 s in, harness.zs kills Barons
  with the held gun, Daggerfall's -dfskillsnowtest (DoomerfallSkillsNowTest.cs) logs every skill change, runs a rest's
  level check and the sheet's level-ups, and Doom's console then saves and loads the game so the test logs the skills
  before and after.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, and -norun.
"""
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

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\skillsnow")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\perkpopups")
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\findnpc-stage")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
SAVE = STAGE / "run" / "saves" / "save18.zds"


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", SOURCE / "uzdoom"), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64"), ("data", SOURCE / "data")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log", "PortableAppdata", "work"))
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    for name in ("doomerfall-launcher.exe", "dfitems.pk3"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    (REVIEW / "saves").mkdir(exist_ok=True)
    shutil.copy2(SAVE, REVIEW / "saves" / "start.zds")
    write_demo()
    print("assembled", REVIEW)


def launch_args(here, run, extra_uz=(), extra_df=(), extra_mods=()):
    """The launcher's arguments for a flow session; here is the review folder, run the folder for logs and saves."""
    data = here / "data"
    uz = ["-dfflow", "-config", str(run / "uzdoom.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(run / "uz.log"),
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+vid_fullscreen", "0", *extra_uz]
    df = ["-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(run / "df.log"), "-screen-fullscreen", "0", *extra_df]
    command = ["--nodraw", "--uzdoom", str(here / "uzdoom" / "uzdoom.exe"), "--dfu", str(here / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [here / "dfitems.pk3", here / "doomerfall.pk3", here / "doomerfall-drla.pk3", *extra_mods]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    return command


def write_demo():
    def quote(a):
        return f'"{a}"' if " " in a or "\\" in a else a
    args = launch_args(Path("%HERE%"), Path("%HERE%play"), ["+wait 700;load start.zds"], ["-screen-width", "1280", "-screen-height", "800"])
    line = " ".join(quote(str(a)).replace("%HERE%\\", "%HERE%") for a in args)
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Skills rise the moment they are earned. About 20 s after Doom's title, Doom loads a saved game in the town by\r\n"
        "rem Privateer's Hold. Fight with one gun: each time its skill earns a point, \"Your <skill> skill has improved.\"\r\n"
        "rem shows at once with the fanfare, without resting. A level you earn waits for your next rest (the HUD says\r\n"
        "rem \"You have reached level N\" and the character sheet opens), and every level earned by then comes at that rest.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\\saves\" mkdir \"%HERE%play\\saves\"\r\n"
        "copy /y \"%HERE%saves\\start.zds\" \"%HERE%play\\saves\\start.zds\" >nul\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" {line}\r\n",
        newline="")


def run():
    d = REVIEW / "run"
    shutil.rmtree(d, ignore_errors=True)
    (d / "saves").mkdir(parents=True)
    shutil.copy2(SAVE, d / "saves" / "start.zds")
    shutil.rmtree(REVIEW / "dfu" / "PortableAppdata" / "Saves", ignore_errors=True)
    harness = d / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "SNHarness" }\n')
    test, console = d / "skillsnow-test.log", d / "log-skillsnow.txt"
    # Doom's console: load the stage 20 s in; save and load again 55 s after that, once the test has run its rest.
    chain = "+wait 700;load start.zds;wait " + sys.argv[2] if len(sys.argv) > 2 else "+wait 700;load start.zds;wait 1925"
    chain += ";save skillsnow.zds;wait 350;load skillsnow.zds"
    extra_uz = ["-noactivate", "-nosound", "+logfile", "skillsnow", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
                "+vid_lowerinbackground", "0", chain]
    extra_df = ["-dfskillsnowtest", str(test), "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", "200", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized"] + launch_args(REVIEW, d, extra_uz, extra_df, [harness])
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 195
    while time.time() < end and proc.poll() is None:
        if "SNDONE" in read(test) or any(k in read(console) for k in FATAL):
            time.sleep(2)
            break
        time.sleep(1)
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    for line in read(console).splitlines():
        if line.startswith("SN") or any(k in line for k in FATAL) or "save" in line.lower()[:40]:
            print("uz", line[:200])
    for line in read(d / "uz.log").splitlines():
        if "ui sound" in line or "skillxp" in line or "level" in line.lower() or "save" in line.lower() or "load" in line.lower():
            print("uzlog", line[:220])
    for line in read(d / "df.log").splitlines():
        if any(k in line for k in ("skillxp:", "perks:", "skill point:", "rest:", "save", "load")):
            print("dflog", line[:240])
    print(read(test))
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds), kinds[:6])


def check():
    runs = REVIEW / "run-check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        files = [*mods, str(REVIEW / "doomerfall.pk3")] + ([str(REVIEW / "doomerfall-drla.pk3")] if mods else [])
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"check-{label}.ini"), "-nosound", "-noautoload", "-skill", "3", "-file", *files, "+logfile", f"check-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                   "+map", "E1M1", "+wait 105;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lines = read(log).splitlines()
        print(label, "exit", code, "| lines", len(lines), "| E1M1", any("E1M1" in l for l in lines),
              "| script errors", sum("Script error" in l for l in lines), "| fatal", sum(any(k in l for k in FATAL) for l in lines))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-stdout"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


{"assemble": assemble, "run": run, "check": check}[sys.argv[1]]()
