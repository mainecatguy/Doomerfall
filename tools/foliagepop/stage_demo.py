"""Stages the foliagepop review demo: the build, the data, before/after strips from crossing.py runs, and play.bat.

    python tools/foliagepop/stage_demo.py [--build dir] [--data dir] [--tests dir] [--out dir]
"""
import argparse
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from sheet import ordered  # noqa: E402

PLAY = r"""@echo off
rem Foliage across a location's exit (branch agent/foliagepop-20261201-161356). Doom only, monsters off.
rem
rem   play.bat            the overworld west of Charing. Walk east into the town map (wait until it has loaded), then
rem                       turn around and walk west out of it, looking ahead at the treeline as the overworld loads.
rem   play.bat dungeon    the same at the Ruins of Gaerhart Manor exterior.
rem
rem Before: while the overworld loaded (about half a second) the screen held the town's last frame without the
rem distant view, so the distant trees and ground blinked out. Now that frame keeps them.
rem screenshots\before-town.png and after-*.png show the frames from the automated runs.
set "HERE=%~dp0"
if not exist "%HERE%run\saves" mkdir "%HERE%run\saves"
if not exist "%HERE%run\cache" mkdir "%HERE%run\cache"
set "SPOT=@TOWN@"
if /i "%1"=="dungeon" set "SPOT=@DUNGEON@"
> "%HERE%run\spot.cfg" echo wait 70; dd_tm_warp "%SPOT%"
start "" "%HERE%uzdoom\uzdoom.exe" -iwad "D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD" -file "%HERE%data\ddruntime.pk3" "%HERE%data\overworld.pk3" -config "%HERE%run\uzdoom.ini" -savedir "%HERE%run\saves" -ddtowncache "%HERE%run\cache" -ddconverter "%HERE%data\converter\DungeonConverter.exe" -ddarena2 "D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2" -skill 3 -nomonsters +vid_fullscreen 0 +wipetype 0 +map DDOVER01 +exec "%HERE%run\spot.cfg"
"""


def strip(run, picks, label, out):
    frames = ordered(run)
    w, h = 480, 270
    s = Image.new("RGB", (w * len(picks), h + 20))
    ImageDraw.Draw(s).text((6, 4), label, fill=(255, 255, 255))
    for k, i in enumerate(picks):
        s.paste(Image.open(frames[i]).convert("RGB").resize((w, h)), (k * w, 20))
    s.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=r"D:\dev\DoomDaggerfall-build\uzdoom-foliagepop\Release")
    ap.add_argument("--data", default=r"D:\dev\DoomDaggerfall-build\foliagepop-data")
    ap.add_argument("--tests", default=r"D:\dev\DoomDaggerfall-build\foliagepop-tests")
    ap.add_argument("--out", default=r"D:\dev\DoomDaggerfall-loop\review\foliagepop")
    a = ap.parse_args()
    out, data, tests = Path(a.out), Path(a.data), Path(a.tests)
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "screenshots").mkdir(exist_ok=True)
    shutil.copytree(a.build, out / "uzdoom", dirs_exist_ok=True)
    for name in ("ddruntime.pk3", "overworld.pk3"):
        shutil.copy2(data / name, out / "data" / name)
    shutil.copytree(data / "converter", out / "data" / "converter", dirs_exist_ok=True)
    # Frame index: the "before" run saved every other tic (index = tic / 2 - 1), the fixed runs every tic (tic - 1).
    if (tests / "town-away").exists():
        strip(tests / "town-away", [68, 69, 70], "BEFORE, town edge (Charing): last town frame | frame held while the overworld loads: distant trees gone | overworld",
              out / "screenshots" / "before-town.png")
    strip(tests / "town-fixed", [137, 138, 140], "AFTER, town edge (Charing): last town frame | frame held while the overworld loads | overworld",
          out / "screenshots" / "after-town.png")
    strip(tests / "dungeon-fixed", [137, 139, 141], "AFTER, dungeon exterior edge (Ruins of Gaerhart Manor): last exterior frame | frame held while the overworld loads | overworld",
          out / "screenshots" / "after-dungeon.png")
    # Warp spots 30 tiles west of each location's box (crossing.py group_box): Charing 6021, Ruins of Gaerhart Manor 6187.
    (out / "play.bat").write_text(PLAY.replace("@TOWN@", "30845 47039").replace("@DUNGEON@", "30872 46655"), newline="\r\n")
    print("staged", out)


if __name__ == "__main__":
    main()
