"""The item maker's offers for guns, swords and armor (DoomerfallMakerOffersTest.cs): a -dfflow session loaded from a save.

usage: maker_offers.py assemble | run
assemble: copies the verified batch26 UZDoom, launcher and bridge DLL (no engine change here), dfitems.pk3 and stage data
  from a recent review folder, this worktree's Daggerfall Unity build (Builds/Windows64), builds the Doomerfall packages
  from this worktree, and writes play.bat (-dfmakerdemo) into the review folder.
run: both games with -dfflow and DRLA, at Doom's title. Daggerfall's -dfmakerofferstest reads every picker of the real
  item maker window.
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\enchantgunskills-20261203")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\exact-default-20261203")
ENGINE = Path(r"D:\dev\DoomDaggerfall-build\batch26")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def launch_args(here, run, extra_uz, extra_df):
    data = here / "data"
    uz = ["-dfflow", "-config", str(run / "uzdoom.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(run / "uz.log"),
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+vid_fullscreen", "0", "+wipetype", "0", *extra_uz]
    df = ["-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(run / "df.log"), "-screen-fullscreen", "0", *extra_df]
    command = ["--nodraw", "--uzdoom", str(here / "uzdoom" / "uzdoom.exe"), "--dfu", str(here / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [here / "dfitems.pk3", here / "doomerfall.pk3", here / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    return command


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    skip = shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log", "PortableAppdata", "work", "cache-grid", "grid")
    for name, source in (("uzdoom", ENGINE / "uzdoom" / "Release"), ("dfu",REPO / "daggerfall-unity-master" / "Builds" / "Windows64"), ("data", SOURCE / "data")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=skip)
    plugin = Path("dfu") / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll"
    (REVIEW / plugin).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ENGINE / "bridge" / "Release" / plugin.name, REVIEW / plugin)
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    shutil.copy2(ENGINE / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    shutil.rmtree(REVIEW / "saves", ignore_errors=True)
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    args = launch_args(Path("%HERE%"), Path("%HERE%play"), ["+i_pauseinbackground", "0", "+i_soundinbackground", "1"],
                       ["-dfmakerdemo", "-screen-width", "1280", "-screen-height", "800"])
    line = " ".join(f'"{a}"' if " " in a or "\\" in a or "%" in a else a for a in (str(x).replace("%HERE%\\", "%HERE%") for x in args))
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Item maker and guns. Choose New Game in Doom's menu and make a character. About 10 s after you arrive,\r\n"
        "rem Daggerfall's item maker opens, with a shotgun, a Daedric longsword, a Daedric cuirass and 200000 gold added.\r\n"
        "rem Pick each item and open Powers and Side-Effects. The shotgun should have no Potent Vs and no Low Damage Vs,\r\n"
        "rem Vampiric only \"at range\", and Cast When Strikes only with Wizard's Fire, Ice Bolt, Ice Storm and Fire Storm.\r\n"
        "rem The sword has them all; the cuirass has what armor always had.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\\saves\" mkdir \"%HERE%play\\saves\"\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" {line}\r\n",
        newline="")


def run():
    d = REVIEW / "run"
    shutil.rmtree(d, ignore_errors=True)
    (d / "saves").mkdir(parents=True)
    shutil.rmtree(REVIEW / "dfu" / "PortableAppdata" / "Saves", ignore_errors=True)
    test = d / "maker-offers.log"
    extra_uz = ["-noactivate", "-nosound", "+logfile", "makeroffers", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
                "+vid_lowerinbackground", "0"]
    extra_df = ["-dfmakerofferstest", str(test), "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", "120", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized"] + launch_args(REVIEW, d, extra_uz, extra_df)
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 115
    while time.time() < end and proc.poll() is None:
        if "MODONE" in read(test):
            time.sleep(2)
            break
        time.sleep(1)
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    lines = read(test).splitlines()
    for line in lines:
        if not line.endswith("has a non-empty secondary list") or line.startswith("FAIL"):
            print(line[:400])
    print("secondary lists checked:", sum(line.endswith("has a non-empty secondary list") for line in lines), "| full log:", test)
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds), kinds[:6])


{"assemble": assemble, "run": run}[sys.argv[1]]()
