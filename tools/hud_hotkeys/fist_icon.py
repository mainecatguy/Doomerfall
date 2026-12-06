"""Paired check of the hotkey bar's fist picture (bugfix: the fist was cut off).

usage: fist_icon.py update | mod | row
update: copies the fresh builds (hotkeys.py update) into the review folder.
mod:rebuilds the Doomerfall PK3s into review/fist-icon (a copy of review/hud-hotkeys with its builds).
row: hotkeys.py's paired row test (-dfhotkeyrowtest: fist on key 1, guns on the others, screenshots every 2 s).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
argv, sys.argv = sys.argv, sys.argv[:1]
import hotkeys  # noqa: E402
sys.argv = argv

hotkeys.SUFFIX = "runhaul"  # The newest matching uzdoom, bridge and launcher builds on this machine
hotkeys.hud.UZ_BUILD = hotkeys.hud.BUILD / f"uzdoom-{hotkeys.SUFFIX}" / "Release"
hotkeys.hud.REVIEW =Path(r"D:\dev\DoomDaggerfall-loop\review\fist-icon")
if __name__ == "__main__":
    commands = dict(mod=hotkeys.hud.mod, row=hotkeys.row, update=hotkeys.update)
    commands[sys.argv[1]]()
