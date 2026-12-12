"""Goal magic 09: crowd spells stop at walls and closed doors (DoomerfallCrowdWallTest.zs, +set dd_crowdtest 3).

usage: crowd_walls.py [stock|drla]...
Runs DOOM.WAD E1M1 with doomerfall.pk3 (and the DRLA set for "drla"), no Daggerfall, on quiet_run's private desktop.
Paralyze (2 nearest within 4 m) cast around the player, by touch and at range beside a thin wall and a closed door,
then a big monster whose edge is in range. Prints each case and a RESULT line. The review folder (DD_REVIEW) holds
uzdoom/ and the pk3s.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\crowd-walls"))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def run(label):
    d = REVIEW / "run-walls"
    d.mkdir(parents=True, exist_ok=True)
    log = d / f"log-walls-{label}.txt"
    log.unlink(missing_ok=True)
    mods = [str(MODS / n) for n in DRLA] if label == "drla" else []
    files = mods + [str(REVIEW / "doomerfall.pk3")] + ([str(REVIEW / "doomerfall-drla.pk3")] if mods else [])
    command = [sys.executable, QUIET, "--timeout", "60", "--cwd", str(d), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate",
               "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(d / f"walls-{label}.ini"), "-nosound", "-noautoload", "-skill", "3",
               "-file", *files, "+logfile", f"walls-{label}", "+set", "dd_crowdtest", "3",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
               "+map", "E1M1", "+wait 450;quit"]
    code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    text = log.read_text(errors="replace") if log.exists() else ""
    for line in text.splitlines():
        if "DFCCWALL" in line or re.search(r"DFCC (cast|start|unseen|bolt landed|touch)", line) or "Script error" in line or any(k in line for k in FATAL):
            print(line[:220])
    cases = re.findall(r"DFCCWALL case \d+ affected .* (pass|FAIL)", text)
    print(f"RESULT walls {label}: exit {code}, {cases.count('pass')} passed, {cases.count('FAIL')} failed of {len(cases)}"
          f", done {'DFCCWALL done' in text}")


for label in sys.argv[1:] or ["stock"]:
    run(label)
