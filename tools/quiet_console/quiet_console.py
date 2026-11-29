"""Paired check that a normal launch (dd_debugmessages off) shows no technical line on screen or in the console.

  quiet_console.py e1m1         DOOM.WAD E1M1, stock and with the DRLA set.
  quiet_console.py stage        review\\quietconsole-20261128 from review\\batch19-stage plus this branch's builds.
  quiet_run.py --timeout 200 -- python quiet_console.py newgame     New Game, arrive in the dungeon, save, load.
  quiet_run.py --timeout 200 -- python quiet_console.py town        A building, a dungeon, fast travel, save, load.
  (append "debug" to either to run with +dd_debugmessages 1 as the control.)

The paired runs must run inside quiet_run.py (Doom's window is driven with window messages). After each step they
screenshot the screen and then the open console, then clear the console, so each picture holds that step's lines only.
Pictures and logs are in <review>\\run-checks\\<run>\\. Judge the pictures by eye; the log lists the diagnostics.
Uses Doom's -ddqa channel (dd_qa.cpp) to send console commands.
"""
import json
import math
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LOOP = Path(r"D:\dev\DoomDaggerfall-loop")
REVIEW = LOOP / "review" / "quietconsole-20261128"
SOURCE = LOOP / "review" / "batch19-stage"
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
DAGGER = str(GAME / "DAGGER")
MODS = [Path(r"D:\dev\DoomDaggerfall\GameMods") / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue")
DIAG = re.compile(r"^(DD[A-Z]+|DF[A-Z]+|DFMesh:|\[bridge\]|Doomerfall:|doomitems:|dfg |look: )")

sys.path[:0] = [str(REPO / "tools" / "new_game"), str(REPO / "tools" / "qa")]

NOTES = """rem No diagnostics on screen or console. Choose New Game in Doom's menu.
rem What to try: New Game, enter a building and a dungeon, fast travel, save and load. Only messages meant for you should
rem appear on screen, and the console (~) should hold no DD.../DF.../doomitems/[bridge] lines.
rem The diagnostics still go to run\\log-uzdoom.txt. play-debug.bat shows them on screen and in the console again."""


def stage():
    if REVIEW.exists():  # Keep run-checks: the pictures and logs are the evidence the notes cite.
        for old in REVIEW.iterdir():
            if old.name != "run-checks":
                shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(SOURCE, REVIEW, ignore=shutil.ignore_patterns("run", "run-*", "play-dev.bat"), dirs_exist_ok=True)
    release = BUILD / "uzdoom-quiet" / "Release"
    for source in [release / "uzdoom.exe", *release.glob("*.pk3")]:
        shutil.copy2(source, REVIEW / "uzdoom" / source.name)
    shutil.copy2(BUILD / "launcher-quiet" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(BUILD / "bridge-quiet" / "Release" / "doomerfall_bridge.dll",
                 REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll")
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    # The converter copies door_objects.zs into these packages verbatim; apply its two warning fixes to the copies.
    fixes = ((b"i < text.Length(); i++", b"i < int(text.Length()); i++"), (b"(n >> 2) < f[1].Length()", b"(n >> 2) < int(f[1].Length())"))
    for name in ("ddruntime.pk3", "privateershold_doors.pk3"):
        path, made = REVIEW / "data" / name, REVIEW / "data" / (name + ".new")
        with zipfile.ZipFile(path) as zin, zipfile.ZipFile(made, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info)
                if info.filename.lower().endswith((".zs", ".zsc", ".txt")):
                    for old, new in fixes:
                        data = data.replace(old, new)
                zout.writestr(info, data)
        made.replace(path)
    lines = (SOURCE / "play.bat").read_text(encoding="utf-8").splitlines()
    rest = [l for l in lines if not l.startswith(("@echo off", "rem"))]
    for name, extra in (("play.bat", ""), ("play-debug.bat", " --uzdoom-arg +dd_debugmessages --uzdoom-arg 1")):
        body = ["@echo off", *NOTES.splitlines(),
                *(l.replace("--uzdoom-arg -dfflow", "--uzdoom-arg +logfile --uzdoom-arg uzdoom" + extra + " --uzdoom-arg -dfflow", 1) for l in rest)]
        (REVIEW / name).write_text("\r\n".join(body) + "\r\n", encoding="utf-8", newline="")
    print("staged", REVIEW)


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


class Session:
    def __init__(self, name, debug, uz_extra, dfu_extra):
        self.run = REVIEW / "run-checks" / (name + ("-debug" if debug else ""))
        shutil.rmtree(self.run, ignore_errors=True)
        (self.run / "saves").mkdir(parents=True)
        (self.run / "qa").mkdir()
        self.uz_log, self.df_log = self.run / "uz.log", self.run / "df.log"
        self.console, self.launcher = self.run / "log-console.txt", self.run / "launcher.log"
        data = REVIEW / "data"
        uz = ["-noactivate", "-nosound", "-noautoload", "-skill", "3", "-ddqa", str(self.run / "qa"),
              "-config", str(self.run / "test.ini"), "-savedir", str(self.run / "saves"), "-dfbridgelog", str(self.uz_log),
              "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"),
              "-ddarena2", DAGGER + r"\ARENA2", "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0",
              "+screenshot_dir", str(self.run), "+con_scaletext", "1", "+con_notifytime", "20",
              "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
              "+dd_debugmessages", "1" if debug else "0", *uz_extra]
        dfu = ["-dfbridgelog", str(self.df_log), "-dfmute", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800", *dfu_extra]
        command = [str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw", "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"),
                   "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
                   "--uzdoom-cwd", str(self.run), "--log", str(self.launcher)]
        for mod in [*MODS, *(data / n for n in DATA), REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
            command += ["--mod", str(mod)]
        for a in uz:
            command += ["--uzdoom-arg", a]
        for a in dfu:
            command += ["--dfu-arg", a]
        self.seq = 0
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def close(self):
        if self.proc.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True)

    def wait(self, test, seconds, what):
        end = time.time() + seconds
        while time.time() < end and self.proc.poll() is None:
            if test():
                return True
            if any(k in read(self.console) for k in FATAL):
                print("FATAL in the log")
                return False
            time.sleep(0.1)
        print("not seen:", what)
        return False

    def send(self, text):
        self.seq += 1
        cid = f"c{self.seq}"
        with open(self.run / "qa" / "inbox.txt", "a", newline="\n") as f:
            f.write(f"{cid} {text}\n")
        return cid

    def ask(self, text, seconds=10):
        cid = self.send(text)
        end = time.time() + seconds
        while time.time() < end:
            for raw in read(self.run / "qa" / "outbox.jsonl").splitlines():
                try:
                    obj = json.loads(raw)
                except ValueError:
                    continue
                if obj.get("id") == cid:
                    return obj
            time.sleep(0.05)
        return {}

    def con(self, command):
        self.ask("con " + command)

    def dismiss(self, label):
        """A Daggerfall message box pauses Doom; picture it, then close it as a player would."""
        import run_new_game as ng
        for attempt in range(4):
            uz = read(self.uz_log)
            if uz.rfind("Daggerfall opened menu") <= uz.rfind("ui: closed"):
                return
            if not attempt:
                self.con(f'screenshot "{(self.run / (label + "-box.png")).as_posix()}"')
                time.sleep(0.5)
            ng.key(ng.doom_window(self.launcher), (0x0D, 0x4E, 0x1B, 0x1B)[attempt])
            time.sleep(1.0)

    def step(self, label, settle=2.0, pages=0):
        """Screen picture (with any notify lines), then the open console, then clear it for the next step."""
        time.sleep(settle)
        self.dismiss(label)
        screen, console = self.run / f"{label}-screen.png", self.run / f"{label}-console.png"
        self.con(f'screenshot "{screen.as_posix()}"')
        time.sleep(0.5)
        self.con("toggleconsole")
        time.sleep(1.0)
        self.con(f'screenshot "{console.as_posix()}"')
        time.sleep(0.5)
        for page in range(pages):  # Page Up through older lines: the whole history since startup.
            import run_new_game as ng
            for _ in range(5):
                ng.key(ng.doom_window(self.launcher), 0x21)
            self.con(f'screenshot "{(self.run / f"{label}-console-up{page + 1}.png").as_posix()}"')
            time.sleep(0.5)
        self.con("toggleconsole")
        time.sleep(0.8)
        self.con("clear")
        time.sleep(0.3)
        print("step", label, screen.exists() and console.exists(), "map", self.ask("pos").get("map"))

    def saved_and_loaded(self):
        before = read(self.console).count("Game saved")
        self.con("save qc check")
        self.wait(lambda: read(self.console).count("Game saved") > before, 30, "Game saved")
        self.step("saved", 1.0)
        mark = len(read(self.console))
        self.con("load qc")
        self.wait(lambda: "DD" in read(self.console)[mark:] and self.ask("pos", 2).get("df_phase") == 3, 40, "loaded")
        self.step("loaded", 4.0)

    def report(self):
        log = read(self.console)
        diag = [l for l in log.splitlines() if DIAG.match(l)]
        print("log:", len(log.splitlines()), "lines,", len(diag), "diagnostic; kinds",
              " ".join(sorted({DIAG.match(l).group(1).strip() for l in diag})))
        print("fatal:", [l for l in log.splitlines() if any(k in l for k in FATAL)][:3])


def e1m1():
    """DOOM.WAD E1M1 with no bridge, stock and with the DRLA set. Each runs under quiet_run.py itself."""
    run = REVIEW / "run-checks" / "e1m1"
    run.mkdir(parents=True, exist_ok=True)
    for name, extra in (("stock", []), ("drla", ["-file", *map(str, MODS), str(REVIEW / "dfitems.pk3"), str(REVIEW / "doomerfall.pk3")])):
        shot, log = run / f"{name}.png", run / f"log-{name}.txt"
        shot.unlink(missing_ok=True)
        log.unlink(missing_ok=True)
        out = subprocess.run([sys.executable, r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py", "--timeout", "45", "--cwd", str(run), "--",
                              str(REVIEW / "uzdoom" / "uzdoom.exe"), "-config", str(run / f"{name}.ini"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), *extra,
                              "+logfile", name, "+vid_fullscreen", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
                              "+vid_lowerinbackground", "0", "+map", "E1M1", f'+wait 140; screenshot "{shot.as_posix()}"; wait 5; quit'],
                             capture_output=True)
        text = read(log)
        print(name, "exit", out.returncode, "screenshot", shot.exists(), "E1M1 banner", "E1M1 - " in text, "fatal", [l for l in text.splitlines() if any(k in l for k in FATAL)][:3])


def newgame(debug):
    import run_new_game as ng
    s = Session("newgame", debug, ["-dfflow", "-dfnewgametest", "once", "-dfuitest", "0"], ["-dfflow", DAGGER])
    try:
        tries, last, hwnd = 0, "", None
        end = time.time() + 70
        while time.time() < end and s.proc.poll() is None and "both games running" not in read(s.uz_log):
            uz = read(s.uz_log)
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
        if "both games running" not in read(s.uz_log):
            print("New Game did not finish; last window", last)
            return
        s.step("arrived", 3.0, pages=12)
        s.saved_and_loaded()
    finally:
        s.close()
        s.report()


def town(debug):
    import qa
    s = Session("travel" if "travelonly" in sys.argv else "town", debug, ["+map", "DDT07154"], ["-dfsynctest", DAGGER])
    try:
        if not s.wait(lambda: s.ask("pos", 2).get("df_phase") == 3, 60, "sync phase 3"):
            return
        s.con("god")
        s.step("town", 3.0)
        if "travelonly" in sys.argv:
            travel(s)
            s.saved_and_loaded()
            return
        rows = [r.split() for r in qa.lumps(REVIEW / "data" / "cache" / "T07154.ddt")["DDDOORS"].decode().splitlines() if r.strip()]
        home = s.ask("pos")
        doors = [list(map(float, r[3:8])) for r in rows if r[0] == "0"]
        doors.sort(key=lambda d: math.hypot(d[0] - home["x"], d[1] - home["y"]))

        def at_door(door):
            x, y, _, nx, ny = door
            s.ask(f"teleport {x + nx * 48:.1f} {y + ny * 48:.1f} nan {math.degrees(math.atan2(-ny, -nx)):.1f}")

        def use_door(seconds):
            before = s.ask("pos").get("map")
            s.con("dd_tm_use 1")
            changed = s.wait(lambda: s.ask("pos", 2).get("map") not in (None, before), seconds, "map change")
            time.sleep(2.0)
            s.dismiss("door")
            return changed

        def turn_around():  # The way out is behind the player on arrival.
            inside = s.ask("pos")
            if "x" in inside:
                s.ask(f"teleport {inside['x']:.1f} {inside['y']:.1f} nan {(inside['angle'] + 180) % 360:.1f}")

        for door in doors[:6]:  # A shut shop or house refuses; try the next.
            at_door(door)
            if use_door(12):
                break
        s.step("building", 4.0)
        turn_around()
        use_door(20)
        s.step("building-exit", 3.0)
        at_door(next(list(map(float, r[3:8])) for r in rows if r[0] == "1"))
        use_door(40)
        s.step("dungeon", 4.0)
        turn_around()
        use_door(30)
        s.step("dungeon-exit", 3.0)
        travel(s)
        s.saved_and_loaded()
    finally:
        s.close()
        s.report()


def travel(s, row=2):
    """Fast travel through Daggerfall's own map, as tools/fast_travel_arrival does it."""
    import run_new_game as ng
    s.con("netevent df_fast_travel")
    if not s.wait(lambda: re.search(r"opened menu 1 at", read(s.uz_log)), 20, "travel map"):
        s.step("travel-refused")
        return
    ng.SURFACE[:] = [int(v) for v in re.findall(r"opened menu 1 at (\d+)x(\d+)", read(s.uz_log))[-1]]
    hwnd = ng.doom_window(s.launcher)
    time.sleep(1.0)
    ng.click(hwnd, 20, 190)  # I'm At.
    time.sleep(0.7)
    ng.key(hwnd, 0x0D)  # Open the region.
    time.sleep(0.7)
    ng.key(hwnd, 0x4C)  # The location list.
    time.sleep(0.6)
    mark = len(read(s.df_log))
    ng.click(hwnd, 100, 64 + row * 6, 2)
    if s.wait(lambda: "top window is DaggerfallMessageBox" in read(s.df_log)[mark:], 5, "confirm box"):
        time.sleep(0.3)
        ng.key(hwnd, 0x59)
    if s.wait(lambda: "top window is DaggerfallTravelPopUp" in read(s.df_log)[mark:], 8, "travel popup"):
        time.sleep(0.4)
        ng.key(hwnd, 0x42)  # Begin.
    s.wait(lambda: "travel: Doom reached" in read(s.df_log)[mark:], 40, "arrival")
    s.step("travel", 4.0)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    debug = "debug" in sys.argv[2:]
    if mode == "stage":
        stage()
    elif mode == "e1m1":
        e1m1()
    elif mode in ("newgame", "town"):
        {"newgame": newgame, "town": town}[mode](debug)
    else:
        sys.exit(__doc__)
