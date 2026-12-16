"""Extraction Playtest start spot clear of enemies (card extractionstart 01) in the paired game.

  clear_paired.py assemble   review\\extractionstart-01: the extraction-playtest data and launcher with this worktree's
                             UZDoom (uzdoom-extractionstart), launcher (launcher-extractionstart), bridge DLL (bridge-extractionstart), Daggerfall Unity
                             build (daggerfall-unity-master\\Builds\\Windows64) and mod.
  quiet_run.py --timeout 400 -- python clear_paired.py run

"run" starts a paired session with the launcher's --extraction flag in the City of Daggerfall, enters the town's dungeon
door (god mode, as extraction_paired.py does), and checks from the logs that the start waited for Daggerfall's monsters
(the monsters were spawned before the spot was chosen), that the spot was clear or the enemies near it were killed, and
that the arrival autosave came after the move. Logs: <review>\\run-checks\\clear\\.
"""
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "extraction"))
import extraction_paired as ep  # noqa: E402

SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\extraction-playtest")
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\extractionstart-01")
UZDOOM = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-extractionstart\Release")
LAUNCHER = Path(r"D:\dev\DoomDaggerfall-build\launcher-extractionstart\Release\doomerfall-launcher.exe")
BRIDGE = Path(r"D:\dev\DoomDaggerfall-build\bridge-extractionstart\Release\doomerfall_bridge.dll")
ep.REVIEW = REVIEW
ep.qc.REVIEW = REVIEW


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("data", "modcompat", "uzdoom"):
        if not (REVIEW / name).exists():
            shutil.copytree(SOURCE / name, REVIEW / name, ignore=shutil.ignore_patterns("Saves", "*.log"))
    # Daggerfall Unity built from this worktree, so its bridge bindings match; portable settings from the source build.
    shutil.rmtree(REVIEW / "dfu", ignore_errors=True)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu")
    shutil.copy2(SOURCE / "dfu" / "Portable.txt", REVIEW / "dfu" / "Portable.txt")
    shutil.copytree(SOURCE / "dfu" / "PortableAppdata", REVIEW / "dfu" / "PortableAppdata", ignore=shutil.ignore_patterns("Saves", "*.log"))
    for name in ("dfitems.pk3", "modcompat.pk3", "credits.txt"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    shutil.copytree(UZDOOM, REVIEW / "uzdoom", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    shutil.copy2(LAUNCHER, REVIEW / "doomerfall-launcher.exe")
    # The bridge DLL must match the UZDoom build's bridge layout: built from this worktree's bridge/.
    shutil.copy2(BRIDGE, REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll")
    build = [sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py")]
    subprocess.check_call(build + [str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call(build + ["--drla", str(REVIEW / "doomerfall-drla.pk3")])
    print("assembled", REVIEW)


def run():
    s = ep.Session("clear", True, ["+map", "DDT07154"], ["-dfsynctest", ep.qc.DAGGER])
    try:
        if not s.wait(lambda: s.ask("pos", 2).get("df_phase") == 3, 90, "sync phase 3"):
            return
        pos, rows = ep.town_rows(s)
        dungeon = [list(map(float, r[3:8])) for r in rows if r[0] == "1"]
        s.ask("god")
        umark = len(s.uz())
        cmark = len(ep.qc.read(s.console))
        entered = dungeon and ep.use_door(s, dungeon[0], 60)
        ep.check("entered the town's dungeon", entered, str(s.ask("pos").get("map")))
        time.sleep(6.0)
        console = ep.qc.read(s.console)[cmark:]
        bridge = s.uz(umark)
        lines = [l for l in console.splitlines() if "DDEXTRACT" in l or "DDENC" in l and "spawned" in l]
        print("\n".join(l[:300] for l in lines[-12:]))
        start = re.search(r"DDEXTRACT start node (\d+) at (\S+) (\S+)", console)
        ep.check("a start spot was chosen", start, start.group(0) if start else "no DDEXTRACT start line")
        verdict = re.search(r"DDEXTRACT (clear: .*|no clear spot .*)", console)
        ep.check("clear, or the enemies near it killed", verdict, verdict.group(1) if verdict else "")
        living = re.search(r"(\d+) living enemies", verdict.group(1)) if verdict else None
        ep.check("the dungeon's monsters existed when the spot was chosen", living and int(living.group(1)) > 0,
                 living.group(0) if living else "")
        waited = re.search(r"waited (\d+) tics", verdict.group(1)) if verdict else None
        print("waited:", waited and waited.group(1))
        b = bridge.splitlines()
        ready = next((i for i, l in enumerate(b) if "setup: monsters ready" in l), None)
        mine = next((i for i, l in enumerate(b) if "setup: extraction start ready" in l), None)
        auto = next((i for i, l in enumerate(b) if "autosave for a map change" in l), None)
        print("bridge order: monsters ready", ready, "extraction start ready", mine, "arrival autosave", auto)
        ep.check("the start was released after the monsters", ready is not None and mine is not None and mine > ready)
        ep.check("the arrival autosave came after the move", auto is None or (mine is not None and auto > mine),
                 "no arrival autosave seen" if auto is None else "")
        s.shot("dungeon-start")
    finally:
        s.close()
        s.report()


if __name__ == "__main__":
    {"assemble": assemble, "run": run}[sys.argv[1]]()
