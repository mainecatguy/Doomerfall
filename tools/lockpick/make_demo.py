"""Builds the lockpicking sounds demo folder: a UZDoom build, the Doomerfall mod and tools/lockpick/demo.

    python -I tools/lockpick/make_demo.py --build <uzdoom Release folder> --out <demo folder>

The folder's play.bat (written here) runs DOOM.WAD E1M1 with no monsters; an attempt with 3 targets, 3 picks and
2 retries starts two seconds in and again after each one ends. Daggerfall's clips come from the player's DAGGER.SND.
"""
import argparse, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNTIME = ["brightmaps.pk3", "game_support.pk3", "game_widescreen_gfx.pk3", "lights.pk3", "sndfile.dll",
           "soft_oal.dll", "uzdoom.exe", "uzdoom.pk3", "fm_banks", "soundfonts"]
PLAY = r'''@echo off
rem Lockpicking sounds demo (2026-12-12): Doom E1M1 with the Doomerfall mod, no monsters, sound on.
rem Two seconds in, a lockpick attempt starts: 3 white targets, 3 lockpicks, 2 retries per pick.
rem Fire or Use when the gold chevron is over a white target.
rem   - a target turns green: Daggerfall's ButtonClick (clip 360)
rem   - the last target turns green, the lock opens: Daggerfall's ActivateLockUnlock (clip 316)
rem   - a miss with a retry left: no sound (the ring flashes red), as before
rem   - a pick breaks (no retries left), the last pick too: your own pick-breaking sound
rem Escape quits an attempt. Two seconds after any attempt ends, a new one starts with 3 picks again.
rem The Daggerfall clips are read from your DAGGER.SND (-ddarena2). Log: run\uzdoom.log in this folder.
set "HERE=%~dp0"
if not exist "%HERE%run" mkdir "%HERE%run"
start "" "%HERE%uzdoom\uzdoom.exe" -iwad "D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD" -file "%HERE%doomerfall" "%HERE%demo" -ddarena2 "D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2" -config "%HERE%run\uzdoom.ini" -savedir "%HERE%run" +logfile "%HERE%run\uzdoom.log" -skill 3 -nomonsters +map E1M1 +vid_fullscreen 0
'''


def copy(src, dst):
    if os.path.isdir(src):
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "uzdoom"), exist_ok=True)
    for f in RUNTIME:
        copy(os.path.join(a.build, f), os.path.join(a.out, "uzdoom", f))
    copy(os.path.join(ROOT, "mods", "doomerfall", "src"), os.path.join(a.out, "doomerfall"))
    copy(os.path.join(ROOT, "tools", "lockpick", "demo"), os.path.join(a.out, "demo"))
    with open(os.path.join(a.out, "play.bat"), "w", newline="\r\n") as f:
        f.write(PLAY)
    print("demo written to", a.out)


if __name__ == "__main__":
    main()
