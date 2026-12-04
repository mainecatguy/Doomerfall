"""Builds review\\lightparity-night\\play: the batch26-stage play folder with this worktree's UZDoom build and the
staged Daggerfall Unity build (night.py stage), plus a play.bat that starts at night in Gothway Garden.

    python tools/lightparity/make_demo.py [--uzdoom-build uzdoom-outdoorpacks]
"""
import argparse
import shutil
from pathlib import Path

SRC = Path(r"D:\dev\DoomDaggerfall-loop\review\batch26-stage")
DST = Path(r"D:\dev\DoomDaggerfall-loop\review\lightparity-night\play")
DFU = Path(r"D:\dev\DoomDaggerfall-loop\review\lightparity-night\dfu")

ap = argparse.ArgumentParser()
ap.add_argument("--uzdoom-build", default="uzdoom-outdoorpacks")
a = ap.parse_args()
build = Path(r"D:\dev\DoomDaggerfall-build") / a.uzdoom_build / "Release"

kept_bat = (DST / "play.bat").read_bytes() if (DST / "play.bat").exists() else None  # its try-list was written by hand
if DST.exists():
    shutil.rmtree(DST)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("run", "run-checks", "uzdoom", "dfu", "play-*.bat"))
(DST / "uzdoom").mkdir()
for f in (SRC / "uzdoom").iterdir():
    b = build / f.name
    if f.is_dir():
        shutil.copytree(f, DST / "uzdoom" / f.name)
    elif b.exists():
        shutil.copy2(b, DST / "uzdoom" / f.name)
    else:
        shutil.copy2(f, DST / "uzdoom" / f.name)
        print("kept staged", f.name)
shutil.copytree(DFU, DST / "dfu")
if kept_bat:
    (DST / "play.bat").write_bytes(kept_bat)
print("demo", DST)
