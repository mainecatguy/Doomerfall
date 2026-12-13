"""Builds the lockpicking demo folder: a UZDoom build, the Doomerfall mod and tools/lockpick/demo.

    python -I tools/lockpick/make_demo.py --build <uzdoom Release folder> --out <demo folder>

The folder's play.bat (written here) runs DOOM.WAD E1M1 with no monsters; an attempt with 3 targets, 3 picks and
2 retries starts two seconds in and again after each one ends. Daggerfall's clips come from the player's DAGGER.SND.
UZDoom's +logfile takes a bare name and writes log-<name>.txt in the working folder, so play.bat starts it in run.
"""
import argparse, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNTIME = ["brightmaps.pk3", "game_support.pk3", "game_widescreen_gfx.pk3", "lights.pk3", "sndfile.dll",
           "soft_oal.dll", "uzdoom.exe", "uzdoom.pk3", "fm_banks", "soundfonts"]
PLAY = r'''@echo off
rem Lockpicking hit feedback demo (2026-12-13): Doom E1M1 with the Doomerfall mod, no monsters, sound and music on.
rem Two seconds in, a lockpick attempt starts: 3 white targets, 3 lockpicks, 2 retries per pick.
rem Fire or Use when the gold chevron is over a white target.
rem   - a target turns green: it pops (swells, flashes pale, wiggles, settles green) and Daggerfall's ButtonClick
rem     (clip 360) plays, now raised to full scale so the music no longer buries it
rem   - the last target turns green, the lock opens: ActivateLockUnlock (clip 316); the ring stays a moment so the
rem     last target's pop is seen
rem   - a miss with a retry left, or a pick breaking: your own pick-breaking sound (and the ring flashes red)
rem Escape quits an attempt. Two seconds after any attempt ends, a new one starts with 3 picks again.
rem The Daggerfall clips are read from your DAGGER.SND (-ddarena2). Log: run\log-uzdoom.txt in this folder.
set "HERE=%~dp0"
if not exist "%HERE%run" mkdir "%HERE%run"
start "" /D "%HERE%run" "%HERE%uzdoom\uzdoom.exe" -iwad "D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD" -file "%HERE%doomerfall" "%HERE%demo" -ddarena2 "D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2" -config "%HERE%run\uzdoom.ini" -savedir "%HERE%run" +logfile uzdoom -skill 3 -nomonsters +map E1M1 +vid_fullscreen 0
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
