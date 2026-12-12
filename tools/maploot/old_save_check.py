"""Supply crate piles removed (owner, 2026-12-09): a save made in a dungeon before the change still loads after it.

usage: quiet_run.py --timeout 400 -- python old_save_check.py <play folder> --old <old DungeonConverter.exe>
           --new <new DungeonConverter.exe> --work <dir outside the repo>

<play folder> is a staged game (scripts/play/install.py layout); it is used in place, so pass a copy. Converts Privateer's
Hold (as install.py does) with both converters and checks the old map had supply crate piles and the new one has none.
Then, with quiet_console.py's paired session (New Game straight into Privateer's Hold):
  1. old map: New Game, arrive, "save oldsave": the save made before the change;
  2. new map: New Game, arrive, then "load oldsave" (copied in from step 1): it must resume both games in Privateer's
     Hold with no fatal error, and the player's position must match the one saved.
Prints PASS or FAIL lines; screenshots and logs stay in each session's run folder.

Known result (2026-12-12): step 2 fails with UZDoom's "Savegame is from a different level" (p_saveg.cpp): a Doom save
holds the map's MD5, and any converter change to a map's TEXTMAP changes it. With --kept-map, step 2 keeps the map
the player already had converted (what the town cache does) and installs the new converter: that load passes.
"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "quiet_console"))
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
DUNGEON, SLUG = "Privateer's Hold", "privateershold"


def option(name):
    return sys.argv[sys.argv.index(name) + 1]


def convert(exe, out):
    shutil.rmtree(out, ignore_errors=True)
    res = subprocess.run([exe, DUNGEON, "--out", str(out), "--exact-shape", "--arena2", ARENA2], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, errors="replace", timeout=300)
    line = next((l for l in res.stdout.splitlines() if l.startswith("loot placed: ")), "")
    subprocess.run([exe, DUNGEON, "--export-mesh", "--runtime-dungeon", "--out", str(out), "--arena2", ARENA2],
                   stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
    return line


def main():
    play = Path(sys.argv[1]).resolve()
    work = Path(option("--work")).resolve()
    sys.argv.append(f"review={play}")  # quiet_console reads its folder from argv when imported
    import quiet_console as qc
    ng = __import__("run_new_game")

    old_line, new_line = convert(option("--old"), work / "old"), convert(option("--new"), work / "new")
    print("old map:", old_line)
    print("new map:", new_line)
    ok = "Cache=" in old_line and "Cache=" not in new_line and "Removed_pile_spot=" in new_line
    print("PASS" if ok else "FAIL", "old map has piles, new map none")
    data = play / "data"
    for suffix in ("_mesh.pk3", "_doors.pk3"):  # The same for both: geometry and doors do not depend on loot.
        shutil.copy2(work / "new" / (SLUG + suffix), data / (SLUG + suffix))

    def session(name, wad):
        shutil.copy2(wad, data / (SLUG + ".wad"))
        s = qc.Session(name, False, ["-dfflow", "-dfnewgametest", "once", "-dfuitest", "0"], ["-dfflow", qc.DAGGER])
        tries, last, hwnd = 0, "", None
        end = time.time() + 90
        while time.time() < end and s.proc.poll() is None and "both games running" not in qc.read(s.uz_log):
            uz = qc.read(s.uz_log)
            size = re.search(r"opened menu 4 at (\d+)x(\d+)", uz)
            if not size or "ui: closed" in uz[uz.rfind("opened menu 4"):]:
                time.sleep(0.05)
                continue
            ng.SURFACE[:] = [int(size.group(1)), int(size.group(2))]
            hwnd = hwnd or ng.doom_window(s.launcher)
            if not hwnd:
                continue
            top = ng.top_window(s.df_log)
            tries = tries + 1 if top == last else 0
            last = top
            ng.act(hwnd, top, tries)
            time.sleep(0.15)
        arrived = "both games running" in qc.read(s.uz_log)
        print(name, "New Game arrived:", arrived)
        if arrived:
            s.step("arrived", 3.0)
        return s, arrived

    # 1. Before the change: save in the old map.
    s, arrived = session("oldsave-before", work / "old" / (SLUG + ".wad"))
    saved_pos = {}
    try:
        if arrived:
            before = qc.read(s.console).count("Game saved")
            s.con("save oldsave before")  # save <filename> [description]: one word each
            s.wait(lambda: qc.read(s.console).count("Game saved") > before, 30, "Game saved")
            saved_pos = s.ask("pos")
            print("saved at", json.dumps(saved_pos))
            time.sleep(2.0)
    finally:
        s.close()
        s.report()
    saves = list((s.run / "saves").glob("oldsave*"))
    print("PASS" if saves else "FAIL", "save made in the old map:", [p.name for p in saves])
    if not saves:
        sys.exit(1)

    # 2. After the change: load that save with the new map.
    # --kept-map: the player's map is the one already converted before the change (the town cache keeps converted
    # dungeons; it has no version key), with the new converter installed for every place not yet converted.
    kept = "--kept-map" in sys.argv
    if kept:
        shutil.copytree(Path(option("--new")).parent, data / "converter", dirs_exist_ok=True)
    s, arrived = session("oldsave-after-kept" if kept else "oldsave-after", work / ("old" if kept else "new") / (SLUG + ".wad"))
    loaded, pos = False, {}
    try:
        if arrived:
            for p in saves:
                shutil.copy2(p, s.run / "saves" / p.name)
            mark = len(qc.read(s.console))
            s.con("load oldsave")
            loaded = s.wait(lambda: "both games resumed" in qc.read(s.console)[mark:], 40, "loaded")
            s.step("loaded", 4.0)
            pos = s.ask("pos")
            print("loaded at", json.dumps(pos))
    finally:
        s.close()
        s.report()
    fatal = [l for l in qc.read(s.console).splitlines() if any(k in l for k in qc.FATAL)]
    same = bool(pos) and pos.get("map") == saved_pos.get("map") and all(
        abs(float(pos.get(k, 0)) - float(saved_pos.get(k, 0))) < 2 for k in ("x", "y", "z"))
    print("PASS" if loaded and not fatal else "FAIL", "old save loads (" + ("player's map kept, new converter installed" if kept else "map reconverted by the new converter") + "); fatal:", fatal[:3])
    print("PASS" if same else "FAIL", "player where the save put them:", saved_pos, "->", pos)
    sys.exit(0 if ok and loaded and not fatal and same else 1)


if __name__ == "__main__":
    main()
