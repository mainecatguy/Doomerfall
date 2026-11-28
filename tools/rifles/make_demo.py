"""Builds the Rifles perks demo folder with a one-click play.bat.

usage: python tools/rifles/make_demo.py <play folder> <demo folder> [--check]

<play folder> is a paired play folder whose doomerfall.pk3 was built from this worktree (rifle_perks.py's work/play).
--check runs the demo's own launch for 60 seconds on a private desktop (quiet_run.py) and looks for script errors.
"""
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
WADS = r"D:\dev\DoomDaggerfall\GameResources\wads"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
MODS = r"D:\dev\DoomDaggerfall\GameMods"


def launch_args(demo):
    """The launcher's command line; %HERE% stands for the demo folder."""
    command = [str(demo / "game" / "doomerfall-launcher.exe")]
    command += ["--uzdoom", str(demo / "game" / "uzdoom" / "uzdoom.exe"), "--dfu", str(demo / "game" / "dfu" / "DaggerfallUnity.exe")]
    command += ["--iwad", WADS + r"\DOOM2.WAD"]
    for mod in [MODS + "\\" + f for f in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]:
        command += ["--mod", mod]
    command += ["--mod", str(demo / "game" / "doomerfall.pk3"), "--mod", str(demo / "game" / "rifle-demo.pk3")]
    command += ["--uzdoom-cwd", str(demo / "run"), "--log", str(demo / "run" / "launcher.log")]
    for arg in ["-config", str(demo / "run" / "uzdoom.ini"), "-savedir", str(demo / "run" / "saves"), "-noautoload", "-skill", "3",
                "+set", "dd_ruletest", "1", "+map", "MAP07", "+vid_fullscreen", "0", "+i_pauseinbackground", "0",
                "+logfile", "demo"]:
        command += ["--uzdoom-arg", arg]
    for arg in ["-dfsynctest", DAGGER, "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]:
        command += ["--dfu-arg", arg]
    return command


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    source, demo = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    game = demo / "game"
    if not game.exists():
        shutil.copytree(source, game, ignore=shutil.ignore_patterns("run", "Saves", "*.ini", "log-*", "rifle-perks.pk3"))
    shutil.copy2(source / "doomerfall.pk3", game / "doomerfall.pk3")
    with zipfile.ZipFile(game / "rifle-demo.pk3", "w") as z:
        z.write(Path(__file__).with_name("rifle_demo.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "RifleDemo" }\n')
        z.writestr("cvarinfo.txt", "server int rifle_demo_skill = 100;\n")
    (demo / "run").mkdir(exist_ok=True)

    line = subprocess.list2cmdline(launch_args(demo)).replace(str(demo), "%~dp0.")
    (demo / "play.bat").write_text(
        "@echo off\n"
        "rem Rifles perks demo: DOOM2 MAP07 with the rifles and Rifles skill 100. Console: rifle_demo_skill 0/25/50/75/100.\n"
        'if not exist "%~dp0run" mkdir "%~dp0run"\n'
        'start "" ' + line + "\n")
    print("wrote", demo / "play.bat")

    if "--check" in sys.argv:
        args = launch_args(demo)
        args.insert(1, "--minimized")
        args += ["--uzdoom-arg", "-nosound"]
        subprocess.run([sys.executable, QUIET, "--timeout", "45", "--", *args], capture_output=True)
        log = demo / "run" / "log-demo.txt"
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        errors = [l for l in text.splitlines()
                  if re.search(r'Script error, "(doomerfall|rifle-demo)|VM execution aborted|Fatal error|rifle-demo\.pk3:\S+, line', l)]
        print("errors:", errors[:5], "| demo started:", "Rifles demo: skill" in text)
        sys.exit(0 if not errors and "Rifles demo: skill" in text else 1)


if __name__ == "__main__":
    main()
