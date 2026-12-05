"""Paired test of the Doomguy preset class (DoomerfallClassCards.cs, CreateCharClassSelect.cs, DoomerfallDoomguyTest.cs).

usage: python tools/doomguy/doomguy_test.py [--no-copy]

Copies this checkout's Daggerfall Unity build (daggerfall-unity-master/Builds/Windows64) over the demo's dfu folder
(review/doomguy19end, keeping its bridge DLL and portable settings), then launches both games once through the launcher and
quiet_run.py: UZDoom on DOOM.WAD E1M1 with the DRLA set and the demo's doomerfall pk3s, Daggerfall Unity with
-dfsynctest and -dfdoomguytest. The Daggerfall side checks the class list (guns mode on and off), picking Doomguy, its
description popup, skills, hit points per level, spell point and advancement multipliers, forbidden materials and lack of
other advantages, a new Doomguy's character sheet (with a screenshot), the starting gun rule, that the 18 classic classes keep
their cards, and a save and load. It writes ok/FAIL lines and a RESULT line, which this prints.
"""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEMO = Path(r"D:\dev\DoomDaggerfall-loop\review\doomguy19end")
BUILD = REPO / "daggerfall-unity-master" / "Builds" / "Windows64"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [MODS / f for f in ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]]
BG = ["+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0"]


def copy_build():
    dfu = DEMO / "dfu"
    for f in BUILD.iterdir():
        if f.name in ("PortableAppdata",) or f.name.endswith("_BurstDebugInformation_DoNotShip"):
            continue
        if f.is_dir():
            shutil.copytree(f, dfu / f.name, dirs_exist_ok=True)
        else:
            shutil.copy2(f, dfu / f.name)


def main():
    if "--no-copy" not in sys.argv:
        copy_build()
    run = DEMO / "test-run"
    run.mkdir(exist_ok=True)
    result, uz_log, df_log = run / "doomguy-test.txt", run / "doomguy-uz.log", run / "doomguy-df.log"
    for p in (result, uz_log, df_log):
        p.unlink(missing_ok=True)
    uz = ["-noactivate", "-config", str(run / "doomguy.ini"), "-dfbridgelog", str(uz_log), "-nosound", "-skill", "3",
          "-nomonsters", "+map", "E1M1"] + BG
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", DAGGER, "-dfdoomguytest", str(result), "-screen-fullscreen", "0",
          "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", "120", "--", str(DEMO / "doomerfall-launcher.exe"), "--minimized",
               "--uzdoom", str(DEMO / "uzdoom" / "uzdoom.exe"), "--dfu", str(DEMO / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", IWAD, "--uzdoom-cwd", str(run), "--log", str(run / "doomguy-launcher.log")]
    for mod in DRLA + [DEMO / "doomerfall.pk3", DEMO / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for a in uz:
        command += ["--uzdoom-arg", a]
    for a in df:
        command += ["--dfu-arg", a]
    print("launcher exit", subprocess.run(command, capture_output=True, text=True).returncode)
    lines = result.read_text(encoding="utf-8", errors="replace").splitlines() if result.exists() else []
    for line in lines:
        print(line)
    ok = bool(lines) and lines[-1] == "RESULT PASS"
    if not lines or not lines[-1].startswith("RESULT"):
        print("RESULT FAIL (test did not finish)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
