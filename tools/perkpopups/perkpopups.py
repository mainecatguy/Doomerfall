"""Perk popups and the skill point fanfare in a -dfflow session loaded from a save, as the owner plays.

usage: perkpopups.py assemble | run | check
assemble: copies this worktree's builds (UZDoom, bridge and launcher from the passiveguards-*2 folders, configured from
  this worktree; Daggerfall Unity from Builds/Windows64) and the find-NPC stage's data into the review folder, and
  writes play.bat (a normal flow session, no test flags).
run: both games with -dfflow and DRLA, Doom loads the stage's save from its console 20 s in. Daggerfall's
  -dfperkpopupstest (DoomerfallPerkPopupsTest.cs) buys the perk skill nearest its next perk level up to it, logs the popup, then starts a new
  character with every skill at 100 (held until Doom arrives) and logs that no popup follows. Doom's log shows the
  fanfare ("ui sound N from Daggerfall").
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

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\perkpopups")
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\findnpc-stage")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
UZ_BUILD = BUILD / "passiveguards-uz2" / "Release"
SOUND = BUILD / "uzdoom-launcher" / "Release"
BRIDGE_DLL = BUILD / "passiveguards-bridge2" / "Release" / "doomerfall_bridge.dll"
LAUNCHER = BUILD / "passiveguards-launcher2" / "Release" / "doomerfall-launcher.exe"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
SAVE = STAGE / "run" / "saves" / "save18.zds"
# Test runs only (not play.bat): god mode every tic, so the town's monsters cannot kill the player while the perk
# popups are bought and checked. Every tic because loading the save and the bridge's new-game freeze clear it.
GOD_HARNESS = """version "4.10"
class PKGodHarness : EventHandler
{
    override void WorldTick()
    {
        let mo = players[consoleplayer].mo;
        if (mo && mo.health > 0)
            players[consoleplayer].cheats |= CF_GODMODE;
    }
}
"""


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", UZ_BUILD), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64"), ("data", STAGE / "data")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log", "PortableAppdata", "work"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
        shutil.copy2(SOUND / dll, REVIEW / "uzdoom" / dll)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BRIDGE_DLL, plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    shutil.copy2(LAUNCHER, REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(STAGE / "dfitems.pk3", REVIEW / "dfitems.pk3")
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
        "rem Perk popups in a normal flow session (as the play folder starts one). About 20 s after Doom's title, Doom loads a\r\n"
        "rem saved game in the town by Privateer's Hold. Earn Skill XP by fighting, then open the Skills menu (Doomerfall\r\n"
        "rem Controls) and buy points up to 25/50/75/100 of a gun skill or Jumping: on closing the menu a \"New perk\" box shows\r\n"
        "rem and the skill point fanfare plays.\r\n"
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
    test, console = d / "perks-test.log", d / "log-perks.txt"
    extra_uz = ["-noactivate", "-nosound", "+logfile", "perks", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
                "+vid_lowerinbackground", "0", "+wait 700;load start.zds"]
    extra_df = ["-dfperkpopupstest", str(test), "-screen-width", "640", "-screen-height", "360"]
    god = d / "pkgod-harness.pk3"
    with zipfile.ZipFile(god, "w") as z:
        z.writestr("zscript.txt", GOD_HARNESS)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "PKGodHarness" }\n')
    command = [sys.executable, QUIET, "--timeout", "200", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized"] + launch_args(REVIEW, d, extra_uz, extra_df, [god])
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 195
    while time.time() < end and proc.poll() is None:
        if "PKDONE" in read(test) or any(k in read(console) for k in FATAL):
            time.sleep(2)
            break
        time.sleep(1)
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    for line in read(console).splitlines():
        if any(k in line for k in FATAL):
            print("uz", line[:200])
    for line in read(d / "uz.log").splitlines():
        if "ui sound" in line or "opened menu" in line or "new game" in line.lower():
            print("uzlog", line[:200])
    for line in read(d / "df.log").splitlines():
        if "perks:" in line or "skill point:" in line or "flow:" in line or "new game:" in line or "skillxp: bought" in line:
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
        print(label, "exit", code, "| lines", len(lines), "| E1M1", any("E1M1" in l for l in lines), "| bridge lines", sum("bridge" in l.lower() for l in lines),
              "| script errors", sum("Script error" in l for l in lines), "| fatal", sum(any(k in l for k in FATAL) for l in lines))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-stdout"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


{"assemble": assemble, "run": run, "check": check}[sys.argv[1]]()
