"""Placed gun material (materials 01), with Daggerfall and Doom together, against an installed play folder.

usage: paired.py <play folder> fresh|save|load|inventory|check [--out <results folder name>]
  fresh      a real New Game in the Privateer's Hold start dungeon; take the converter-placed gun nearest the start.
  save       the same with another New Game, with a bundled autosave just before the take.
  load       loads the save run's autosave in fresh copies of both games, takes the gun again, then autosaves.
  inventory  loads the load run's autosave (the gun is in Daggerfall's inventory) and autosaves once more.
  check      the gun, its floor seed and its Daggerfall material are the same in fresh, save and load, and the gun is
             in Daggerfall's save with that material after the take and after a load.
Wrap the whole script in quiet_run.py: it starts the launcher itself, so its window driver shares the games' desktop.
Config, saves and logs go to <play folder>/../<out> (default "run").
"""
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "new_game"))
import run_new_game as ng  # noqa: E402  (its window-message driver for Daggerfall's creation screens)

MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
TIMEOUT = 240
FATAL = ("DIED WITH FATAL", "VM execution aborted")
MODES = {"fresh": 0, "save": 1, "load": 2, "inventory": 3}


def mods(play):
    data = play / "data"
    compat = [play / "modcompat" / n for n in ("walpurgis-dfc.pk3", "schism-dfc.pk3", "schism-patch-dfc.pk3")]
    drla = [MODS / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
    own = [data / n for n in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")]
    own += [play / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3", "modcompat.pk3")]
    return [m for m in compat if m.exists()] + drla + own


def make_harness(out, name):
    harness = out / f"harness-{name}.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@MODE@", str(MODES[name])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "PGHarness" }\n')
    return harness


def autosaves(folder):
    return sorted(folder.glob("*auto*.zds"), key=lambda p: p.stat().st_mtime)


def run(play, out, name):
    saves = out / ("saves" if name in ("save", "load", "inventory") else f"saves-{name}")
    saves.mkdir(parents=True, exist_ok=True)
    if name == "save":
        for old in saves.glob("*.zds"):
            old.unlink()
    resume = None
    if name in ("load", "inventory"):
        found = autosaves(saves)
        if not found:
            sys.exit("no autosave to load")
        resume = saves / f"{name}-input.zds"  # A copy: the run's own autosave reuses the autosave slot.
        shutil.copy2(found[-1], resume)
    uz_log, df_log, console, launcher = out / f"{name}-uz.log", out / f"{name}-df.log", out / f"log-{name}.txt", out / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = play / "data"
    uz = ["-noactivate", "-nosound", "-config", str(out / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log),
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", ng.DAGGER + r"\ARENA2",
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    df = ["-dfbridgelog", str(df_log), "-dfmute", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    if resume:
        uz += ["-skill", "3", "+map", "MAP01", "-dfloadtest", f"resume:{resume}"]
        df += ["-dfsynctest", ng.DAGGER]
    else:
        uz += ["-dfflow", "-dfnewgametest", "once", "-dfuitest", "0"]
        df += ["-dfflow", ng.DAGGER]
    command = [str(play / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(play / "uzdoom" / "uzdoom.exe"), "--dfu", str(play / "dfu" / "DaggerfallUnity.exe"), "--iwad", ng.IWAD,
               "--uzdoom-cwd", str(out), "--log", str(launcher)]
    for mod in mods(play) + [make_harness(out, name)]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    started = time.time()
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline, result, hwnd, tries, last, answered, escaped = time.time() + TIMEOUT, "timeout", None, 0, "", 0, 0
    try:
        while time.time() < deadline and proc.poll() is None:
            time.sleep(0.1)
            text, uzt, dft = ng.read(console), ng.read(uz_log), ng.read(df_log)
            if any(k in text for k in FATAL) or re.search(r"Script error.*harness", text):
                result = "fatal"
                break
            if "PGDONE" in text:
                result = re.search(r"PGDONE (.*)", text).group(1).strip()
                time.sleep(2)
                break
            hwnd = hwnd or ng.doom_window(launcher)
            if not hwnd:
                continue
            # A Daggerfall window opened by the take's Use press (a loot pile took it) is closed, so the harness fails visibly.
            if "PGTAKE" in text and dft.count("opened, surface") > dft.count("closed, reason") and escaped < 6:
                time.sleep(1.5)
                ng.key(hwnd, 0x1B)
                escaped += 1
                continue
            if resume:
                continue
            if "both games running" not in uzt:  # Character creation.
                size = re.search(r"opened menu 4 at (\d+)x(\d+)", uzt)
                if not size or "ui: closed" in uzt[uzt.rfind("opened menu 4"):]:
                    continue
                ng.SURFACE[:] = [int(size.group(1)), int(size.group(2))]
                top = ng.top_window(df_log)
                tries = tries + 1 if top == last else 0
                last = top
                ng.act(hwnd, top, tries)
                time.sleep(0.15)
                continue
            # A window Daggerfall opened by itself, such as the tutorial question: answer No, then Esc if it stays.
            own = dft.count("ui: menu 7 opened") - dft.count("ui: menu 7 closed")
            if own > 0 and answered < 12:
                time.sleep(1.5)
                ng.key(hwnd, 0x4E if answered % 2 == 0 else 0x1B)
                answered += 1
                time.sleep(0.5)
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    made = [s for s in autosaves(saves) if s.stat().st_mtime > started]
    if made:
        shutil.copy2(made[-1], out / f"{name}-output.zds")
    lines = [l for l in ng.read(console).splitlines() if l.startswith("PG") or any(k in l for k in FATAL)]
    lines += ["df " + l for l in ng.read(df_log).splitlines() if re.search(r"doomitems: take|area level|autosave|bundled", l, re.I)]
    (out / f"result-{name}.txt").write_text(f"result: {result}\n" + "\n".join(lines) + "\n")
    print(f"{name} result:", result)
    for line in lines:
        print(line[:220])


def saved_guns(zds):
    """The Doom guns in a bundled save's Daggerfall inventory: (doom class, material) for each."""
    with zipfile.ZipFile(zds) as z:
        text = z.read("doomerfall/daggerfall/SaveData.txt").decode("utf-8-sig", errors="replace")
    data = json.loads(text)
    guns = []

    def walk(node):
        if isinstance(node, dict):
            if "nativeMaterialValue" in node and any(isinstance(v, str) and "Pickup" in v for v in node.values()):
                cls = next(v for v in node.values() if isinstance(v, str) and "Pickup" in v)
                guns.append((cls, node["nativeMaterialValue"], node.get("shortName", "")))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(data)
    return guns


def check(out):
    ok = True
    takes = {}
    for name in ("fresh", "save", "load"):
        text = (out / f"result-{name}.txt").read_text()
        pick = list(dict.fromkeys(re.findall(r"^PGTAKE (\S+) seed (\w+) spawned at (.*)$", text, re.M)))
        stored = re.findall(r'doomitems: take \d+ "([^"]+)".*? material (\w+) at area level (\d+)', text, re.M)
        passed = text.startswith("result: passed") and "PGTAKEN" in text
        takes[name] = (pick, stored)
        print(f"{name:6} {text.splitlines()[0]}, {len(pick)} guns tried, {len(stored)} taken")
        for row in pick:
            print("        floor", row)
        for row in stored:
            print("        Daggerfall", row)
        ok &= passed and bool(pick) and bool(stored) and all(row[1] != "00000000" for row in pick)
    base = takes["fresh"]
    for name in ("save", "load"):
        if takes[name] != base:
            ok = False
            print(f"DIFF fresh vs {name}: {base} / {takes[name]}")
    after_take, after_load = out / "load-output.zds", out / "inventory-output.zds"
    after_take, after_load = (p if p.exists() else None for p in (after_take, after_load))
    names = ["Iron", "Steel", "Silver", "Elven", "Dwarven", "Mithril", "Adamantium", "Ebony", "Orcish", "Daedric"]
    wanted = sorted((cls, material) for cls, material, _ in takes["load"][1])
    found = {}
    for label, zds in (("after the take", after_take), ("after a load", after_load)):
        guns = saved_guns(zds) if zds else []
        found[label] = sorted((cls.split("|")[0], names[m] if 0 <= m < len(names) else str(m)) for cls, m, _ in guns)
        print(f"Daggerfall save {label} ({zds.name if zds else 'missing'}): {found[label]}")
        missing = [w for w in wanted if w not in found[label]]  # Starter guns are in the save too.
        if missing:
            ok = False
            print("  MISSING taken guns:", missing)
    if found["after the take"] != found["after a load"]:
        ok = False
        print("DIFF the guns in Daggerfall's save changed across the load")
    print("PLACED GUN MATERIAL", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    play = Path(sys.argv[1]).resolve()
    name = "run"
    if "--out" in sys.argv:
        i = sys.argv.index("--out")
        name = sys.argv[i + 1]
        del sys.argv[i:i + 2]
    out = play.parent / name
    out.mkdir(exist_ok=True)
    if sys.argv[2] == "check":
        check(out)
    elif sys.argv[2] == "compile":  # UZDoom alone with the mods and the harness, -norun: exit 1337 means it all compiled.
        files = mods(play) + [make_harness(out, "fresh")]
        code = subprocess.call([str(play / "uzdoom" / "uzdoom.exe"), "-iwad", ng.IWAD, "-norun", "-nosound", "-noactivate",
                                "-config", str(out / "check.ini"), "-file", *map(str, files), "+logfile", "check"], cwd=out,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        print("exit", code)
    else:
        for step in sys.argv[2:]:
            run(play, out, step)
