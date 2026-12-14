"""Runs uzdoom.exe on DOOM.WAD E1M1 with the DRLA set, through quiet_run, with test flags, and prints the test's lines.
usage: python flash_engine_run.py EXE RUNDIR [--timeout S] [--grep PREFIX] -- FLAGS...
  e.g. -- -ddflashtest WORKDIR   (the engine's ammo flashes against flash_check.py --keep's references)
       -- -ddtinttest REFDIR     (the material tint against tools/material_tint/port_ref.py's references)
RUNDIR gets the private config, run.log (+logfile) and run.out (stdout). Exit code: uzdoom's."""
import os, subprocess, sys

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = r"D:\dev\DoomDaggerfall\GameResources"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]


def main():
    args = sys.argv[1:]
    flags = args[args.index('--') + 1:] if '--' in args else []
    args = args[:args.index('--')] if '--' in args else args
    exe, run = args[0], os.path.abspath(args[1])
    timeout = args[args.index('--timeout') + 1] if '--timeout' in args else '600'
    prefix = args[args.index('--grep') + 1] if '--grep' in args else 'DD'
    os.makedirs(run, exist_ok=True)
    cmd = [sys.executable, QUIET, "--timeout", timeout, "--cwd", run, "--", exe, "-iwad", os.path.join(GAME, "wads", "DOOM.WAD"),
           "-config", os.path.join(run, "run.ini"), "-noautoload", "-file", *[os.path.join(MODS, n) for n in DRLA], *flags,
           "+logfile", os.path.join(run, "run.log"), "+vid_fullscreen", "0", "+i_pauseinbackground", "0",
           "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "E1M1", "-stdout"]
    with open(os.path.join(run, "run.out"), "w") as so:
        code = subprocess.call(cmd, stdin=subprocess.DEVNULL, stdout=so, stderr=subprocess.STDOUT)
    for line in open(os.path.join(run, "run.out"), errors="replace"):
        if line.startswith(prefix): print(line.rstrip())
    print(f"exit {code}")
    sys.exit(code)


if __name__ == '__main__':
    main()
