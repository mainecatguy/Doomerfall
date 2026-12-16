"""Extraction Playtest (lane extraction, cards 01 and 02) in the paired game.

  extraction_paired.py assemble     review\\extraction-playtest: play-20261214b's data plus this worktree's UZDoom,
                                    bridge, launcher, Daggerfall Unity build and mod.
  quiet_run.py --timeout 600 -- python extraction_paired.py run [steps]   the checks below (all steps by default).
  quiet_run.py --timeout 200 -- python extraction_paired.py noflag        without the flag: save works, death is death.

Steps of "run" (one paired session started in the City of Daggerfall with --extraction):
  rules    in a game the save and load commands are refused; DEV: FORCE SAVE makes a save ("before").
  dungeon  enter the town's dungeon door; Doom logs where the dungeon start (card 02) put the player.
  death    die there (Doom's suicide, the normal damage path); Daggerfall blacks out, destroys the items, and wakes the
           player in the City of Daggerfall; DEV: FORCE SAVE ("after"); skills, stats and spells match "before".
  home     fast travel to another town, Set Homebase, move away, die: the player wakes at the homebase's x,z.
  hostile  kill a townsperson (a crime) and Set Homebase: refused.
  inv      (with -dfextractioninvtest) before the death Daggerfall gives the player bank gold, a house, a ship, a
           horse and wagon with a load, a sword and gold; after it, only the carried things are gone (extractioninv 01).
  exit     Save and Exit: the exit save is written and both games quit. A second session loads it at the title.
Autosaves are counted at the end (at most two).

Card extraction 03, the flag kept with each game:
  quiet_run.py --timeout 900 -- python extraction_paired.py pergame
    1. A new character made through the real New Game flow (tools/new_game/run_new_game.py) with the flag picked: both
       games log the new character's flag, and its first save holds DoomerfallExtraction.json.
    2. A session without the flag loads that save at Doom's title: the mode runs (save refused, a death is a blackout).
    3. A game without the flag (noflag's save) loaded in a session with the flag: the mode stays off.
Doom's -ddqa channel (dd_qa.cpp) sends console commands. Logs: <review>\\run-checks\\<name>\\.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(REPO / "tools" / "quiet_console"), str(REPO / "tools" / "new_game"), str(REPO / "tools" / "qa")]
import quiet_console as qc  # noqa: E402

REVIEW = Path(os.environ.get("DD_EXTRACTION_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\extraction-playtest"))
LANE = "extraction"  # builds come from <BUILD>\uzdoom-<LANE>, bridge-<LANE>, launcher-<LANE>
while sys.argv[1:2] in (["--review"], ["--lane"]):  # extraction_paired.py [--review <folder>] [--lane <name>] <mode> ...
    if sys.argv[1] == "--review":
        REVIEW = Path(sys.argv[2])
    else:
        LANE = sys.argv[2]
    del sys.argv[1:3]
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\play-20261214b")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
qc.REVIEW = REVIEW
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (": " + detail if detail else ""), flush=True)
    return ok


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("data", "modcompat"):
        if not (REVIEW / name).exists():
            shutil.copytree(SOURCE / name, REVIEW / name)
    for name in ("dfitems.pk3", "modcompat.pk3", "credits.txt"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    shutil.rmtree(REVIEW / "uzdoom", ignore_errors=True)
    shutil.copytree(SOURCE / "uzdoom", REVIEW / "uzdoom")  # sound dlls
    shutil.copytree(BUILD / ("uzdoom-" + LANE) / "Release", REVIEW / "uzdoom", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    shutil.rmtree(REVIEW / "dfu", ignore_errors=True)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu")
    shutil.copy2(SOURCE / "dfu" / "Portable.txt", REVIEW / "dfu" / "Portable.txt")  # -dfsynctest and -dfflow need it
    shutil.copytree(SOURCE / "dfu" / "PortableAppdata", REVIEW / "dfu" / "PortableAppdata", ignore=shutil.ignore_patterns("Saves", "*.log"))
    shutil.copy2(BUILD / ("bridge-" + LANE) / "Release" / "doomerfall_bridge.dll",
                 REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll")
    shutil.copy2(BUILD / ("launcher-" + LANE) / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    build = [sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py")]
    subprocess.check_call(build + [str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call(build + ["--drla", str(REVIEW / "doomerfall-drla.pk3")])
    print("assembled", REVIEW)


class Session(qc.Session):
    """quiet_console's paired session, with the launcher's --extraction flag (or none) and no forced start map."""

    def __init__(self, name, extraction, uz_extra, dfu_extra):
        self.run = REVIEW / "run-checks" / name
        if not getattr(self, "keep", False):
            shutil.rmtree(self.run, ignore_errors=True)
        (self.run / "saves").mkdir(parents=True, exist_ok=True)
        shutil.rmtree(self.run / "qa", ignore_errors=True)
        (self.run / "qa").mkdir()
        self.uz_log, self.df_log = self.run / "uz.log", self.run / "df.log"
        self.console, self.launcher = self.run / "log-console.txt", self.run / "launcher.log"
        for p in (self.uz_log, self.df_log, self.console, self.launcher):
            p.unlink(missing_ok=True)
        data = REVIEW / "data"
        uz = ["-noactivate", "-nosound", "-noautoload", "-skill", "3", "-ddqa", str(self.run / "qa"),
              "-config", str(self.run / "test.ini"), "-savedir", str(self.run / "saves"), "-dfbridgelog", str(self.uz_log),
              "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"),
              "-ddarena2", qc.DAGGER + r"\ARENA2", "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0",
              "+screenshot_dir", str(self.run), "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
              "+vid_lowerinbackground", "0", "+dd_debugmessages", "0", *uz_extra]
        dfu = ["-dfbridgelog", str(self.df_log), "-dfmute", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800", *dfu_extra]
        command = [str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw", *(["--extraction"] if extraction else []),
                   "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"),
                   "--iwad", str(qc.GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(self.run), "--log", str(self.launcher)]
        for mod in [*qc.MODS, *(data / n for n in qc.DATA), REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
            command += ["--mod", str(mod)]
        for a in uz:
            command += ["--uzdoom-arg", a]
        for a in dfu:
            command += ["--dfu-arg", a]
        self.seq = 0
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def df(self, mark=0):
        return qc.read(self.df_log)[mark:]

    def uz(self, mark=0):
        return qc.read(self.uz_log)[mark:]

    def shot(self, label):
        self.con(f'screenshot "{(self.run / (label + ".png")).as_posix()}"')
        time.sleep(0.5)

    def force_save(self, label):
        """DEV: FORCE SAVE, then copy the bundle out under a label so the next force save does not replace it."""
        mark = len(self.uz())
        self.con("dd_extraction_forcesave")
        ok = self.wait(lambda: re.search(r"save .*(committed|written|done)", self.uz(mark), re.I) or "DEV: FORCE SAVE queued" in self.uz(mark), 30, "force save")
        time.sleep(6.0)
        found = sorted((self.run / "saves").rglob("*devforcesave*"))
        print("force save files:", [str(p.relative_to(self.run)) for p in found])
        target = self.run / ("save-" + label)
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir()
        for p in found:
            (shutil.copytree if p.is_dir() else shutil.copy2)(p, target / p.name)
        return ok and found


def die(s, label):
    """Doom's suicide; Daggerfall blacks out and wakes the player. Returns the wake and arrival lines."""
    dmark, umark = len(s.df()), len(s.uz())
    s.ask("god off")
    if s.ask("pos").get("health", 0) > 0:  # monsters may have done it already; a suicide sent while dead lands after the wake
        s.ask("con kill")
    blackout = s.wait(lambda: "extraction: the player blacked out" in s.df(dmark), 20, "blackout")
    time.sleep(1.0)
    s.shot(label + "-blackout")
    woke = s.wait(lambda: "extraction: woke" in s.df(dmark), 20, "wake")
    arrived = s.wait(lambda: "extraction: arrived at world" in s.df(dmark), 60, "arrival")
    back = s.wait(lambda: "Doom's player is back" in s.uz(umark), 20, "Doom player back")
    time.sleep(6.0)
    s.dismiss(label)
    s.shot(label + "-awake")
    text = s.df(dmark)
    wake = re.search(r"extraction: woke, .*", text)
    move = re.search(r"extraction: moving the player to (.*), world (-?\d+),(-?\d+)", text)
    arr = re.search(r"extraction: arrived at world (-?\d+),(-?\d+)", text)
    pos = s.ask("pos")
    print(label, "|", wake and wake.group(0), "|", move and move.group(0), "|", arr and arr.group(0), "| doom", pos.get("map"), pos.get("health"))
    check(label + ": blackout, wake, arrival, Doom alive", blackout and woke and arrived and back)
    check(label + ": one blackout", s.df(dmark).count("the player blacked out") == 1)
    death_menu = "Load Last Save" in qc.read(s.console)[-4000:] or "death menu" in s.uz(umark).lower()
    check(label + ": no death menu", not death_menu)
    return wake, move, arr, pos


def save_data(folder):
    """The Daggerfall save inside a bundled save (SaveData.txt), as parsed JSON, or None."""
    for p in list(folder.rglob("SaveData.txt")) + list(folder.rglob("*.zip")) + list(folder.rglob("*.zds")):
        if p.name == "SaveData.txt":
            return json.loads(p.read_text(encoding="utf-8-sig"))
        try:
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if n.endswith("SaveData.txt"):
                        return json.loads(z.read(n).decode("utf-8-sig"))
        except zipfile.BadZipFile:
            pass
    return None


def compare_saves(s):
    a, b = save_data(s.run / "save-before"), save_data(s.run / "save-after")
    if not check("saves readable", a and b, "SaveData.txt in both force saves"):
        return
    pa, pb = a["playerData"]["playerEntity"], b["playerData"]["playerEntity"]
    for key in ("skills", "skillXp", "stats", "level", "maxHealth", "raceTemplate", "careerTemplate"):
        if key in pa:
            check(f"kept after death: {key}", pa[key] == pb.get(key))
    sa, sb = a["playerData"].get("playerEntity", {}).get("spellbook"), b["playerData"].get("playerEntity", {}).get("spellbook")
    check("kept after death: spellbook", sa == sb, f"{len(sa or [])} spells")
    items_a, items_b = pa.get("items") or [], pb.get("items") or []
    kept_b = [i for i in items_b if (i.get("questItemSymbol") and i["questItemSymbol"].get("name"))
              or str(i.get("itemGroup")) in ("Transportation", "Deeds", "23", "24")]
    check("items before death", len(items_a) > 0, f"{len(items_a)} items")
    check("only quest items, horse, wagon and deeds after death", len(items_b) == len(kept_b), f"{len(items_b)} items, {len(kept_b)} kept")
    check("gold after death is 0", pb.get("goldPieces", 0) == 0, f"before {pa.get('goldPieces')}")


def town_rows(s):
    import qa
    pos = s.ask("pos")
    name = pos.get("map", "")
    cache = REVIEW / "data" / "cache" / (name[2:] + ".ddt" if name.startswith("DD") else "")
    if not cache.exists():
        return pos, []
    return pos, [r.split() for r in qa.lumps(cache)["DDDOORS"].decode().splitlines() if r.strip()]


def use_door(s, door, seconds):
    x, y, _, nx, ny = door
    s.ask(f"teleport {x + nx * 48:.1f} {y + ny * 48:.1f} nan {math.degrees(math.atan2(-ny, -nx)):.1f}")
    before = s.ask("pos").get("map")
    s.con("dd_tm_use 1")
    changed = s.wait(lambda: s.ask("pos", 2).get("map") not in (None, before), seconds, "map change")
    time.sleep(3.0)
    s.dismiss("door")
    return changed


def run(steps, name="run"):
    s = Session(name, True, ["+map", "DDT07154"], ["-dfsynctest", qc.DAGGER, *(["-dfextractioninvtest"] if "inv" in steps else [])])
    try:
        if not s.wait(lambda: s.ask("pos", 2).get("df_phase") == 3, 90, "sync phase 3"):
            return
        if "inv" in steps and not check("possessions staged", s.wait(lambda: "extractioninv test: staged" in s.df(), 30, "staged")):
            return
        check("Daggerfall sees the flag", "extraction: Extraction Playtest on" in s.df())
        s.con("dd_extraction_playtest")
        time.sleep(1.0)
        check("dd_extraction_playtest is 1", re.search(r'"dd_extraction_playtest" is "(1|true)"', qc.read(s.console)), "from the launcher's --extraction")
        s.shot("start")
        if "rules" in steps:
            mark = len(s.uz())
            s.con("save extest")
            s.con("load extest")
            time.sleep(2.0)
            check("save command refused", "extraction: refused a save" in s.uz(mark))
            check("load command refused", "extraction: refused a load" in s.uz(mark))
            s.con("menu_save")
            time.sleep(1.0)
            s.shot("rules-savemenu")
            s.con("closemenu")
            s.con("menu_load")
            time.sleep(1.0)
            s.shot("rules-loadmenu")
            s.con("closemenu")
            time.sleep(0.5)
            check("DEV: FORCE SAVE (before)", s.force_save("before"))
        if "dungeon" in steps:
            pos, rows = town_rows(s)
            dungeon = [list(map(float, r[3:8])) for r in rows if r[0] == "1"]
            s.ask("god")  # monsters near the start spot would kill the player before the death step
            entered = dungeon and use_door(s, dungeon[0], 60)
            check("entered the town's dungeon", entered, str(s.ask("pos").get("map")))
            time.sleep(4.0)
            start = [l for l in qc.read(s.console).splitlines() if l.startswith("DDEXTRACT")]
            print("dungeon start:", start[-3:])
            check("dungeon start ran (card 02)", any("start node" in l for l in start) or any("DDEXTRACT" in l for l in start), start[-1] if start else "no DDEXTRACT line")
            s.shot("dungeon")
        if "death" in steps:
            wake, move, arr, pos = die(s, "death")
            check("woke in the City of Daggerfall", move and "City of Daggerfall" in move.group(1))
            check("Doom is in the town", str(pos.get("map", "")).startswith("DDT"), str(pos.get("map")))
            check("DEV: FORCE SAVE (after)", s.force_save("after"))
            compare_saves(s)
            if "inv" in steps:
                inventory(s)
        if "home" in steps:
            qc.travel(s)
            time.sleep(3.0)
            if not s.wait(lambda: "x" in s.ask("pos", 2), 30, "Doom in the new town"):
                return
            here = s.ask("pos")
            dmark = len(s.df())
            s.con("dd_sethomebase")
            s.wait(lambda: "extraction: homebase set" in s.df(dmark) or "Set Homebase refused" in s.df(dmark), 10, "homebase answer")
            home = re.search(r"extraction: homebase set in (.*) at (-?\d+),(-?\d+)", s.df(dmark))
            check("Set Homebase in a peaceful town", home, home.group(0) if home else s.df(dmark)[-300:])
            s.shot("home-set")
            if home:
                s.ask(f"teleport {here['x'] + 600:.1f} {here['y'] + 600:.1f} nan {here.get('angle', 0):.1f}")
                time.sleep(2.0)
                wake, move, arr, pos = die(s, "home-death")
                check("woke at the homebase", arr and abs(int(arr.group(1)) - int(home.group(2))) <= 64 and abs(int(arr.group(2)) - int(home.group(3))) <= 64,
                      f"home {home.group(2)},{home.group(3)}; arrived {arr and arr.groups()}")
        if "hostile" in steps:
            hostile(s)
        if "exit" in steps:
            umark = len(s.uz())
            s.con("dd_extraction_saveexit")
            end = time.time() + 60
            while time.time() < end and s.proc.poll() is None:
                time.sleep(0.2)
            quit_ok = s.proc.poll() is not None
            check("Save and Exit wrote the save and quit", "exit save written, quitting" in s.uz(umark) and quit_ok)
    finally:
        s.close()
        autos = sorted(p.name for p in (s.run / "saves").glob("*auto*.zds"))  # saves are per character (card 03: no extraction folder)
        print("save folder:", sorted(p.name for p in (s.run / "saves").rglob("*.zds")))
        check("at most two autosaves", len(autos) <= 2, str(autos))
        s.report()
    if "exit" in steps:
        resume(s.run)


INV = re.compile(r"extractioninv test: (staged|after wake), bank (\d+), house (-?\d+), ship (\w+), wagon (\d+), gold (\d+), items (\d+) \[(.*)\]")


def inventory(s):
    """extractioninv 01: the death took what the player carried, not what they own."""
    ok = s.wait(lambda: "extractioninv test: after wake" in s.df(), 20, "after-wake state")
    states = {m.group(1): m for m in INV.finditer(s.df())}
    for m in states.values():
        print(m.group(0))
    if not check("staged and after-wake states logged", ok and len(states) == 2):
        return
    a, b = states["staged"], states["after wake"]
    check("bank gold kept", a.group(2) == b.group(2) and int(a.group(2)) >= 12345, f"{a.group(2)} -> {b.group(2)}")
    check("house kept", a.group(3) == b.group(3) == "424242", f"{a.group(3)} -> {b.group(3)}")
    check("ship kept", a.group(4) == b.group(4) == "Small", f"{a.group(4)} -> {b.group(4)}")
    check("wagon load kept", a.group(5) == b.group(5) and int(a.group(5)) >= 2, f"{a.group(5)} -> {b.group(5)}")
    check("carried gold lost", int(a.group(6)) > 0 and b.group(6) == "0", f"{a.group(6)} -> {b.group(6)}")
    after = [i for i in b.group(8).split(";") if i]
    carried = [i for i in after if not (i.endswith(":quest") or i.startswith(("Transportation:", "Deeds:")))]
    check("no carried items but quest items, horse, wagon, deeds", not carried, b.group(8))
    check("horse and wagon kept", "Transportation:94" in after and "Transportation:93" in after, b.group(8))
    check("carried items lost", int(a.group(7)) > len(after), f"{a.group(7)} -> {len(after)}")


def hostile(s):
    """A crime in town (a townsperson killed by the player), then Set Homebase: refused."""
    actors = s.ask("actors 4096 40 npc", 5)
    targets = actors.get("actors", [])
    print("townspeople:", len(targets))
    if not targets:
        check("found a townsperson to kill", False)
        return
    print("kill:", s.ask(f"kill {targets[0]['ref']}", 5))
    time.sleep(3.0)
    dmark = len(s.df())
    s.con("dd_sethomebase")
    s.wait(lambda: "Set Homebase refused" in s.df(dmark) or "homebase set" in s.df(dmark), 10, "homebase answer")
    line = re.search(r"extraction: (Set Homebase refused.*|homebase set.*)", s.df(dmark))
    check("Set Homebase refused in a hostile town", line and "refused" in line.group(1), line.group(1) if line else "no answer")
    s.shot("hostile")


def resume(first_run):
    """A new session with the flag at Doom's title: load the exit save; both games resume."""
    run = REVIEW / "run-checks" / "resume"
    shutil.rmtree(run, ignore_errors=True)
    shutil.copytree(first_run / "saves", run / "saves")
    Session.keep = True
    s = Session("resume", True, ["-dfflow"], ["-dfflow", qc.DAGGER])
    try:
        s.wait(lambda: "hello from UZDoom" in s.df(), 60, "both games up")
        time.sleep(8.0)
        s.shot("title")
        exits = sorted((s.run / "saves").glob("*exitsave*.zds"))
        print("exit save:", [p.name for p in exits])
        if not check("exit save exists", exits):
            return
        check("the exit save holds the game's flag", flag_file(exits[0]))
        mark = len(qc.read(s.console))
        s.con(f"load {exits[0].stem}")
        ok = s.wait(lambda: "both games resumed" in qc.read(s.console)[mark:], 60, "loaded")
        time.sleep(3.0)
        s.dismiss("resume")
        s.shot("resumed")
        check("the exit save loads at the title and the run continues", ok, str(s.ask("pos").get("map")))
    finally:
        Session.keep = False
        s.close()
        s.report()


def mode_lines(text):
    """The mode's own log lines; the game flags lines (card 03) are logged in every session."""
    return [l for l in text.splitlines() if "extraction:" in l and "game flags" not in l and "dd_extraction_playtest set to 0" not in l]


def flag_file(zds):
    """Card 03: a game with Extraction Playtest writes DoomerfallExtraction.json into each of its bundled saves."""
    try:
        with zipfile.ZipFile(zds) as z:
            return any(n.endswith("DoomerfallExtraction.json") for n in z.namelist())
    except (zipfile.BadZipFile, OSError):
        return False


def new_character():
    """Card 03, step 1: the real New Game flow (tools/new_game/run_new_game.py) with the flag picked at startup
    (Daggerfall's -dfextraction). Once both games run, Daggerfall's opening message is closed and DEV: FORCE SAVE makes
    a save through Doom's -ddqa channel."""
    run = REVIEW / "test-run"
    shutil.rmtree(run / "saves", ignore_errors=True)
    shutil.rmtree(run / "qa", ignore_errors=True)
    (run / "qa").mkdir(parents=True)
    d = object.__new__(Session)  # a driver for the session run_new_game.py starts
    d.run, d.seq = run, 0
    d.uz_log, d.df_log, d.console, d.launcher = run / "create-uz.log", run / "create-df.log", run / "log-log-create-txt.txt", run / "create-launcher.log"
    for p in (d.uz_log, d.df_log, d.console, d.launcher):
        p.unlink(missing_ok=True)
    d.proc = subprocess.Popen([sys.executable, str(REPO / "tools" / "new_game" / "run_new_game.py"), "create", "--review", str(REVIEW),
                               "--inside-quiet", "--drla", "--dfu-flag", "-dfextraction", "--uz-flag", "-ddqa", "--uz-flag", str(run / "qa"),
                               "--wait-df", "Doom committed the bundle", "--limit", "240"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        if d.wait(lambda: "new game: both games running" in d.uz(), 150, "new character arrived"):
            time.sleep(3.0)
            d.dismiss("newchar")
            d.ask("god")  # Privateer's Hold's monsters must not interrupt the save
            time.sleep(2.0)
            d.con("dd_extraction_forcesave")
            d.wait(lambda: "Doom committed the bundle" in d.df(), 60, "force save committed")
            time.sleep(3.0)
            d.shot("newchar")
    finally:
        out = d.proc.communicate(timeout=300)[0]
    print(out[-2500:])
    df, uz = d.df(), d.uz()
    check("new character: Daggerfall gives it the startup flag", "game flags from a new character: Extraction Playtest on" in df)
    check("new character: Doom follows", "game flags from Daggerfall (new character): Extraction Playtest on" in uz)
    saves = sorted((run / "saves").glob("*.zds"), key=lambda p: p.stat().st_mtime)
    print("new character's saves:", [p.name for p in saves])
    check("new character's saves hold the flag", saves and all(flag_file(p) for p in saves), str([(p.name, flag_file(p)) for p in saves]))
    return saves[-1] if saves else None


def load_other(name, save, flag, expect):
    """Card 03: load a save at Doom's title in a session started with (flag) or without the startup flag; the game's own
    flag (expect) decides the mode."""
    run = REVIEW / "run-checks" / name
    shutil.rmtree(run, ignore_errors=True)
    (run / "saves").mkdir(parents=True)
    shutil.copy2(save, run / "saves" / save.name)
    Session.keep = True
    s = Session(name, flag, ["-dfflow"], ["-dfflow", qc.DAGGER])
    word = "on" if expect else "off"
    try:
        s.wait(lambda: "hello from UZDoom" in s.df(), 60, "both games up")
        time.sleep(8.0)
        mark = len(qc.read(s.console))
        s.con(f"load {save.stem}")
        ok = s.wait(lambda: "both games resumed" in qc.read(s.console)[mark:], 90, "loaded")
        time.sleep(3.0)
        s.dismiss(name)
        s.shot(name + "-loaded")
        if not check(f"{name}: the save loads", ok, str(s.ask("pos").get("map"))):
            return
        check(f"{name}: Daggerfall takes the save's flag ({word})", f"game flags from the loaded save: Extraction Playtest {word}" in s.df())
        check(f"{name}: Doom follows ({word})", f"game flags from Daggerfall (loaded save): Extraction Playtest {word}" in s.uz())
        s.con("dd_extraction_playtest")
        time.sleep(1.0)
        check(f"{name}: dd_extraction_playtest is {int(expect)}", re.search(r'"dd_extraction_playtest" is "(%s)"' % ("1|true" if expect else "0|false"), qc.read(s.console)[mark:]))
        umark = len(s.uz())
        before = qc.read(s.console).count("Game saved")
        s.con("save pergame")
        time.sleep(4.0)
        refused = "extraction: refused a save" in s.uz(umark)
        check(f"{name}: in-game save {'refused' if expect else 'works'}", refused if expect else (not refused and qc.read(s.console).count("Game saved") > before))
        if expect:
            die(s, name + "-death")
        else:
            dmark, umark = len(s.df()), len(s.uz())
            s.ask("god off")
            s.ask("con kill")
            s.wait(lambda: "death: showing the death menu" in s.uz(umark), 20, "death menu")
            s.shot(name + "-dead")
            check(f"{name}: a death is a death (death menu, no blackout)", "death: showing the death menu" in s.uz(umark) and "blacked out" not in s.df(dmark))
    finally:
        Session.keep = False
        s.close()
        s.report()


def pergame():
    save = new_character()
    if save:
        load_other("pergame-on", save, False, True)
    noflag()
    plain = sorted((REVIEW / "run-checks" / "noflag" / "saves").glob("*nfgame*.zds"))
    if check("noflag made a save", plain):
        load_other("pergame-off", plain[0], True, False)


def noflag():
    """Without the flag: the save command works, and a death is a death (no wake)."""
    s = Session("noflag", False, ["+map", "DDT07154"], ["-dfsynctest", qc.DAGGER])
    try:
        if not s.wait(lambda: s.ask("pos", 2).get("df_phase") == 3, 90, "sync phase 3"):
            return
        check("no extraction without the flag", not mode_lines(s.df()) and not mode_lines(s.uz()), str(mode_lines(s.df() + s.uz())[:3]))
        check("the game's flag is off", "game flags from the startup menu: Extraction Playtest off" in s.df())
        before = qc.read(s.console).count("Game saved")
        s.con("save nfgame")
        check("save works without the flag", s.wait(lambda: qc.read(s.console).count("Game saved") > before, 30, "Game saved"))
        time.sleep(3.0)
        saved = sorted((s.run / "saves").glob("*nfgame*.zds"))
        check("the save holds no flag", saved and not flag_file(saved[0]), str([p.name for p in saved]))
        dmark, umark = len(s.df()), len(s.uz())
        s.ask("con kill")
        s.wait(lambda: "death: showing the death menu" in s.uz(umark), 20, "death menu")
        s.shot("noflag-dead")
        check("death stays death without the flag (Doom's death menu, no wake)",
              "death: showing the death menu" in s.uz(umark) and "extraction:" not in s.df(dmark))
    finally:
        s.close()
        s.report()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "assemble":
        assemble()
    elif mode == "run":
        if sys.argv[2:] == ["inv"]:  # extractioninv 01: the death in the dungeon, with possessions staged
            run(["rules", "dungeon", "death", "inv"], "run-inv")
        elif sys.argv[2:]:
            run(sys.argv[2:])
        else:  # after a death the player has no gold for fast travel, so the homebase steps get their own session
            run(["rules", "dungeon", "death", "exit"], "run-a")
            run(["home", "hostile"], "run-b")
    elif mode == "resume":  # the exit save of the last "run ... exit"
        resume(REVIEW / "run-checks" / "run-a")
    elif mode == "noflag":
        noflag()
    elif mode == "pergame":
        pergame()
    elif mode == "pergame-on":  # the new character and its load only
        save = new_character()
        if save:
            load_other("pergame-on", save, False, True)
    else:
        sys.exit(__doc__)
    if results:
        print(f"{sum(ok for _, ok in results)} of {len(results)} checks passed")
