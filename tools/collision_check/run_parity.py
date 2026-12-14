"""Runs exact_parity.py (Daggerfall's colliders against UZDoom's real collision) on a named set of places.

Usage: python tools/collision_check/run_parity.py <set> [<set> ...]
Sets are listed in SETS. Output goes to D:\\dev\\DoomDaggerfall-build\\collisioncheck\\parity\\<slug>\\parity and the
run log to ...\\collisioncheck\\parity-<set>.log. Uses the newest integration UZDoom build (gun flash merge).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = r"D:\dev\DoomDaggerfall-build\collisioncheck"
DLL = os.path.join(BUILD, "conv", "DungeonConverter.dll")
UZDOOM = r"D:\dev\DoomDaggerfall-build\uzdoom-gunflash\Release\uzdoom.exe"
SETS = {
    # Castle exteriors: keeps and a castle labyrinth (the capitals with palaces are in "capitals").
    "castles": ["group:18", "group:7155", "group:7168", "group:8246"],
    # Other dungeon exteriors: the start dungeon (with its hamlet), a ruin, a graveyard, a barrow.
    "dungeons": ["group:7154", "group:3", "group:47", "group:14227"],
    # Towns of different sizes: hamlet, village, city.
    "towns": ["group:3246", "group:2154", "group:1131"],
    # Capitals: their palaces are the big castle exteriors.
    "capitals": ["group:9183"],
    "wayrest": ["group:9726"],
    "hamlet": ["group:3246"],
    # Interiors: building interiors (tavern, store, temple, guild hall) and dungeons.
    "interiors": ["space:3205705", "space:3205706", "space:10403787", "space:10403539",
                  "Privateer's Hold", "Scourg Barrow", "#630439035", "#6634853"],
}


def main():
    env = dict(os.environ)
    env["DD_PARITY_UZDOOM"] = UZDOOM
    env.pop("DD_GRID_SHAPE", None)
    for name in sys.argv[1:]:
        # "<set>-all": also samples layers Daggerfall's walking flood never reaches (roofs, wall tops, closed rooms),
        # which levitation, climbing and jumping can reach. Separate output folder.
        unfiltered = name.endswith("-all")
        run_env = dict(env, DD_PARITY_UNFILTERED="1") if unfiltered else env
        with open(os.path.join(BUILD, f"parity-{name}.log"), "w") as log:
            subprocess.run([sys.executable, os.path.join(HERE, "..", "dungeon_converter", "exact_parity.py"), DLL,
                            os.path.join(BUILD, "parity-all" if unfiltered else "parity"), "--reach"]
                           + SETS[name[:-4] if unfiltered else name], stdout=log, stderr=subprocess.STDOUT, env=run_env)


if __name__ == "__main__":
    main()
