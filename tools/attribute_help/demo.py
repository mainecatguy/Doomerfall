"""Builds the playable demo in review/attribute-help-20261202: the batch22 integration stage's Doom side and data, with
this worktree's Daggerfall Unity build.

    python tools/attribute_help/demo.py
"""
import shutil
from pathlib import Path

from run_shots import REPO, install

LOOP = Path(r"D:\dev\DoomDaggerfall-loop\review")
REVIEW = LOOP / "attribute-help-20261202"
SOURCE = LOOP / "batch22-stage"  # The integration build this branch starts from. Not modified.

NOTE = """@echo off
rem Doomerfall: corrected attribute help. Choose New Game and make a character, press P for the character sheet,
rem then LEFT-CLICK each attribute. Under Daggerfall's text: the Doomerfall rule and "Yours (value)".
rem New: Strength lists shotguns, explosives and automatics; Agility lists gun damage and no longer promises a dodge;
rem Speed includes climbing and swimming; Luck lists the super crit; Intelligence and Personality say that they
rem multiply gun enchantment damage, which item info shows at base value.
"""


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data"):
        shutil.copytree(SOURCE / name, REVIEW / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.ini", "*.log"))
    for name in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3", "doomerfall-launcher.exe"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    dfu = REVIEW / "dfu"
    shutil.rmtree(dfu, ignore_errors=True)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", dfu,
                    ignore=shutil.ignore_patterns("*.pdb", "PortableAppdata"))
    plugin = Path("DaggerfallUnity_Data", "Plugins", "x86_64", "doomerfall_bridge.dll")
    shutil.copy2(SOURCE / "dfu" / plugin, dfu / plugin)
    (dfu / "Portable.txt").write_text("")
    install.isolate_registry(dfu)
    bat = (SOURCE / "play.bat").read_text()
    (REVIEW / "play.bat").write_text(NOTE + bat[bat.index('set "HERE='):], newline="\r\n")
    print("assembled", REVIEW)


if __name__ == "__main__":
    main()
