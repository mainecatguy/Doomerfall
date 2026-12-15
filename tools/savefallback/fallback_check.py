"""A save whose Doom half no longer fits loads from its Daggerfall half alone (owner, 2026-12-14).

usage: quiet_run.py --timeout 900 -- python fallback_check.py <play folder> --old-map <folder with an older Privateer's Hold>

<play folder> is a staged game (scripts/play/install.py layout); it is used in place. --old-map holds privateershold.wad,
_mesh.pk3 and _doors.pk3 made by another converter (for example D:/dev/DoomDaggerfall-build/supplycrates/savecheck/old).
With quiet_console.py's paired session (New Game straight into Privateer's Hold):
  1. old map: New Game, arrive, kill the nearest monster, "save before": a save made before an update;
  2. the play folder's own map: New Game, then "load before". Doom's half must be left out: the player is back in
     Privateer's Hold with the saved character, items and records, the out-of-date message is shown, the file is unchanged;
  3. same session: "save after", "load after": a save that fits loads as before (both halves restored).
Prints PASS or FAIL lines; screenshots and logs stay in each session's run folder.
"""
import hashlib
import json
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "quiet_console"))
SLUG = "privateershold"
results = []


def check(ok, what):
    results.append(bool(ok))
    print("PASS" if ok else "FAIL", what, flush=True)


def last(pattern, text):
    found = re.findall(pattern, text)
    return found[-1] if found else None


def main():
    play = Path(sys.argv[1]).resolve()
    old = Path(sys.argv[sys.argv.index("--old-map") + 1]).resolve()
    sys.argv.append(f"review={play}")  # quiet_console reads its folder from argv when imported
    import quiet_console as qc
    ng = __import__("run_new_game")
    data, keep = play / "data", play / "data-current"
    if not keep.exists():
        keep.mkdir()
        for suffix in (".wad", "_mesh.pk3", "_doors.pk3"):
            shutil.copy2(data / (SLUG + suffix), keep / (SLUG + suffix))

    def install(source):
        for suffix in (".wad", "_mesh.pk3", "_doors.pk3"):
            shutil.copy2(source / (SLUG + suffix), data / (SLUG + suffix))

    def session(name):
        s = qc.Session(name, False, ["-dfflow", "-dfnewgametest", "once", "-dfuitest", "0"], ["-dfflow", qc.DAGGER])
        tries, prev, hwnd = 0, "", None
        end = time.time() + 150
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
            tries = tries + 1 if top == prev else 0
            prev = top
            ng.act(hwnd, top, tries)
            time.sleep(0.15)
        arrived = "both games running" in qc.read(s.uz_log)
        print(name, "New Game arrived:", arrived, flush=True)
        if arrived:
            s.step("arrived", 3.0)
        return s, arrived

    def save(s, name):
        before = qc.read(s.console).count("Game saved")
        s.con(f"save {name} {name}")
        return s.wait(lambda: qc.read(s.console).count("Game saved") > before, 30, "Game saved")

    try:
        # 1. Before an update: the older map, a kill, a save.
        install(old)
        s, arrived = session("fallback-before")
        saved_pos = {}
        try:
            if arrived:
                monsters = s.ask("actors 6000 3 monster").get("actors", [])
                if monsters:
                    print("kill", json.dumps(s.ask("kill " + monsters[0]["ref"])))
                    time.sleep(2.0)
                save(s, "before")
                saved_pos = s.ask("pos")
                print("saved at", json.dumps(saved_pos), flush=True)
                time.sleep(2.0)
        finally:
            s.close()
            s.report()
        df_before = qc.read(s.df_log)
        made = s.run / "saves" / "before.zds"
        check(made.exists(), "save made in the older map")
        if not made.exists():
            sys.exit(1)

        # 2. After the update: the current map, then that save.
        install(keep)
        s, arrived = session("fallback-after")
        pos, pos2, digest, unchanged = {}, {}, "", False
        try:
            if arrived:
                target = s.run / "saves" / "before.zds"
                shutil.copy2(made, target)
                digest = hashlib.sha256(target.read_bytes()).hexdigest()
                mark = len(qc.read(s.uz_log))
                s.con("load before")
                s.wait(lambda: "both games running from Daggerfall's half" in qc.read(s.uz_log)[mark:], 180, "fallback arrival")
                s.step("loaded", 4.0)  # pictures the message box, then closes it as a player would
                pos = s.ask("pos")
                print("loaded at", json.dumps(pos), flush=True)
                unchanged = hashlib.sha256(target.read_bytes()).hexdigest() == digest
                # 3. A save that fits still loads as before.
                save(s, "after")
                mark = len(qc.read(s.uz_log))
                s.con("load after")
                s.wait(lambda: "both games resumed" in qc.read(s.uz_log)[mark:], 60, "normal load")
                s.step("reloaded", 3.0)
                pos2 = s.ask("pos")
        finally:
            s.close()
            s.report()
    finally:
        install(keep)  # The play folder keeps its own map.
    uz, df = qc.read(s.uz_log), qc.read(s.df_log)
    fatal = [l for l in qc.read(s.console).splitlines() if any(k in l for k in qc.FATAL)]
    check(not fatal, f"no fatal error {fatal[:2]}")
    check(re.search(r"Doom's half left out, map \S+ has changed", uz), "the changed map is noticed: " + (last(r"load \d+: Doom's half left out[^\n]*", uz) or "-"))
    check("Doom's half was left out" in df and "plain load: loading a Daggerfall save with no Doom data" not in df,
          "Daggerfall's half goes on alone, its records not forgotten")
    check("both games running from Daggerfall's half" in uz, "both games run from Daggerfall's half")
    check(pos.get("map") == saved_pos.get("map") and bool(pos), f"player back in the saved dungeon map: {saved_pos.get('map')} -> {pos.get('map')}")
    near = bool(pos) and all(abs(float(pos.get(k, 0)) - float(saved_pos.get(k, 0))) < 16 for k in ("x", "y"))
    check(near, f"player where the save put them: {saved_pos.get('x')},{saved_pos.get('y')} -> {pos.get('x')},{pos.get('y')}")
    check("told the player the save is out of date" in df and (s.run / "loaded-box.png").exists(), "the out-of-date message box was shown (loaded-box.png)")
    check(unchanged, "the save file is unchanged by loading it")
    saved_line = last(r"save \d+: wrote[^\n]*", df_before) or ""
    held = last(r"plain load: [^\n]* held in [^\n]*", df) or ""
    print("  saved:", saved_line[:300])
    print("  held: ", held[:300])
    hp_items = re.search(r"hp (\d+), position", saved_line)
    check(hp_items and f"health {hp_items.group(1)}/" in held and "dungeon Privateer's Hold" in held, "the same character, health and place come back")
    deaths = last(r"monsters: ledger written with (\d+) deaths", df_before)
    fell_back = df[:df.find("Doom's half was left out")]  # the fallback load's restore, not the normal load's after it
    restored = last(r"monsters: ledger restored with (\d+) deaths", fell_back)
    places = last(r"locations: ledger written, (\d+) places, (\d+) facts", df_before)
    places_back = last(r"locations: ledger restored with (\d+) places, (\d+) facts", fell_back)
    print("  deaths saved", deaths, "restored", restored, "; places/facts saved", places, "restored", places_back)
    check(deaths is not None and restored == deaths and places is not None and places_back == places, "the records of kills and places are kept")
    rewritten = re.findall(r"monsters: ledger written with (\d+) deaths", df)
    check(rewritten and int(rewritten[-1]) >= int(deaths or 0), f"they persist into the next save: {rewritten[-1:]}")
    check("both games resumed" in uz and len(re.findall(r"load \d+: Doom's half left out", uz)) == 1, "the save made afterwards fits and loads with both halves")
    check(bool(pos2) and pos2.get("map") == pos.get("map"), f"after that load the player is still in {pos2.get('map')}")
    print("failed:", results.count(False))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
