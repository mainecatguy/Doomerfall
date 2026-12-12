"""Clean loads: a level-up's sheet and Daggerfall's windows must not outlive Doom's close key or a load (paired run).

usage: clean_load.py assemble | run close | run dead | check
assemble: scripts/play/install.py into the review folder (this worktree's builds, fresh data), plus play-levelup.bat.
run close: outside Privateer's Hold with DRLA. Daggerfall's -dfcleanloadtest marks the character ready to level up. The
  driver opens the sheet with Doom's character key (P), so the level-up runs in a Doom menu, then presses P again, which
  is Doom's close key for that menu. Daggerfall must keep the sheet with its "distribute the points" message, as its own
  Exit does. Then the points are spent with clicks and P closes it; the stats must be the spent ones.
run dead: Doom's -dfloadtest death saves, dies, and loads the save from its death screen ("load last"). When Daggerfall's
  player dies the hook raises a level-up as Daggerfall's skill check does; Doom cannot show it, so the sheet stays open
  with its points unspent through the load. After the load the level, stats and max health must be the saved ones, no
  window may be open, and the cached sheet must hold no rollout.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, and -norun.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\clean-load")
BUILD_DIR = Path(r"D:\dev\DoomDaggerfall-build\clean-load")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
TEST_MARK = 0x8000
SHEET = "DaggerfallCharacterSheetWindow"
VK_P = 0x50
# Character sheet in Daggerfall's 320x200 native layout (DaggerfallCharacterSheetWindow.Setup, StatsRollout).
MESSAGE_CLICK = (160, 100)
STATE = re.compile(r"top (\S+) sheet (?:none|leveling (\w+) pool (-?\d+)(?: working ([\d,]+))?) \| level (\d+) stats ([\d,]+) maxhp (\d+) hp (-?\d+)")


def stat_button(i):
    return (155, 16 + 24 * i)


def spinner_up(i):
    return (183, 9 + 24 * i)


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def parse(line):
    m = STATE.search(line)
    if not m:
        return None
    ints = lambda s: [int(v) for v in s.split(",")] if s else None  # noqa: E731
    return dict(top=m.group(1), leveling=m.group(2) == "True", pool=int(m.group(3) or -1), working=ints(m.group(4)),
                level=int(m.group(5)), stats=ints(m.group(6)), maxhp=int(m.group(7)), hp=int(m.group(8)))


def assemble():
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "play" / "install.py"), str(REVIEW), "--build-dir", str(BUILD_DIR)])
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    play = (REVIEW / "play.bat").read_text()
    demo = play.replace("--dfu-arg -dfflow", "--dfu-arg -dfcleanloadtest --dfu-arg \"%HERE%run\\cleanload.log\" --dfu-arg close --dfu-arg -dfflow", 1)
    note = ("@echo off\r\nrem Clean loads demo. Choose New Game (or load a save). Half a second into play a test hook marks the character ready\r\n"
            "rem to level up, once per launch. Press P: the character sheet opens with the level-up's bonus points. Press P again\r\n"
            "rem (Doom's close key): the sheet stays and Daggerfall says to distribute the points, as its own Exit does. Spend them\r\n"
            "rem (click a stat, then its small up arrow) and press P or Exit: the sheet closes with the stats you chose.\r\n")
    body = demo.split("\n", 1)[1] if demo.startswith("@echo off") else demo
    (REVIEW / "play-levelup.bat").write_text(note + body, newline="")


class Doom:
    """Posts window messages to this run's Doom window, on whichever desktop quiet_run put it (as tools/levelup)."""

    def __init__(self, launcher_log):
        self.user = ctypes.WinDLL("user32", use_last_error=True)
        self.user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        self.user.PostMessageW.argtypes = (wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        self.user.OpenDesktopW.restype = wt.HANDLE
        self.user.OpenDesktopW.argtypes = (wt.LPCWSTR, wt.DWORD, wt.BOOL, wt.DWORD)
        self.user.EnumDesktopWindows.argtypes = (wt.HANDLE, ctypes.c_void_p, wt.LPARAM)
        self.user.EnumDesktopsW.argtypes = (wt.HANDLE, ctypes.c_void_p, wt.LPARAM)
        self.user.GetProcessWindowStation.restype = wt.HANDLE
        self.user.CloseDesktop.argtypes = (wt.HANDLE,)
        self.user.SetThreadDesktop.argtypes = (wt.HANDLE,)
        self.surface = (320, 200)
        pids = {int(m) for m in re.findall(r"started UZDoom pid (\d+)", read(launcher_log))}
        names, found = [], []
        desk_proc = ctypes.WINFUNCTYPE(wt.BOOL, wt.LPWSTR, wt.LPARAM)
        win_proc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        keep = [desk_proc(lambda name, _: names.append(name) or True)]
        self.user.EnumDesktopsW(self.user.GetProcessWindowStation(), keep[0], 0)

        def visit(hwnd, _):
            pid = wt.DWORD()
            self.user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in pids and not self.user.GetWindow(hwnd, 4) and self.user.GetWindowTextLengthW(hwnd) > 0:
                found.append(hwnd)
            return True

        callback = win_proc(visit)
        for name in names:
            desk = self.user.OpenDesktopW(name, 0, False, 0x01FF)
            if not desk:
                continue
            before = len(found)
            self.user.EnumDesktopWindows(desk, callback, 0)
            if len(found) > before:
                self.user.SetThreadDesktop(desk)
                del found[:before]
                break
            self.user.CloseDesktop(desk)
        if not found:
            raise RuntimeError(f"could not find this run's Doom window (pids {pids})")
        info = []
        for h in found:
            buf = ctypes.create_unicode_buffer(128)
            self.user.GetClassNameW(h, buf, 128)
            info.append((h, buf.value))
        self.hwnd = next((h for h, c in info if "doom" in c.lower() or c == "MainWindow"), None) or next(
            (h for h, c in info if not c.startswith(("NV", "IME", "MSCTF", "Default IME", "temp_"))), found[0])
        print("  doom window classes:", [c for _, c in info])

    def point(self, x, y):
        width, height = self.surface
        scale = min(width / 320, height / 200)
        return int((height - 200 * scale) / 2 + y * scale) << 16 | int((width - 320 * scale) / 2 + x * scale)

    def press(self, vk):
        scan = self.user.MapVirtualKeyW(vk, 0)
        self.user.PostMessageW(self.hwnd, 0x100, vk, 1 | (scan << 16))
        time.sleep(0.12)
        self.user.PostMessageW(self.hwnd, 0x101, vk, 1 | (scan << 16) | (3 << 30))
        time.sleep(0.6)

    def click(self, xy):
        lp = self.point(*xy)
        for _ in range(2):
            self.user.PostMessageW(self.hwnd, 0x200, TEST_MARK, lp)
            time.sleep(0.4)
        self.user.PostMessageW(self.hwnd, 0x201, 1 | TEST_MARK, lp)
        time.sleep(0.25)
        self.user.PostMessageW(self.hwnd, 0x202, TEST_MARK, lp)
        time.sleep(0.8)


class Run:
    def __init__(self, mode):
        self.mode = mode
        self.dir = REVIEW / f"test-{mode}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.uz_log, self.df_log, self.console = self.dir / "uz.log", self.dir / "df.log", self.dir / "log-cleanload.txt"
        self.launcher, self.views = self.dir / "launcher.log", self.dir / "cleanload.log"
        self.results = []

    def case(self, ok, what):
        self.results.append((bool(ok), what))
        print("CASE", "pass" if ok else "FAIL", what)

    def states(self):
        return [s for s in (parse(l) for l in read(self.views).splitlines()) if s]

    def wait(self, path, pattern, seconds):
        end = time.time() + seconds
        while time.time() < end and self.proc.poll() is None:
            if re.search(pattern, read(path)):
                return True
            if any(k in read(self.console) for k in FATAL):
                return False
            time.sleep(0.2)
        return False

    def go(self):
        for path in (self.uz_log, self.df_log, self.console, self.launcher, self.views, self.dir / "saves" / "cleanload.zds"):
            path.unlink(missing_ok=True)
        uz = ["-noactivate", "-config", str(self.dir / "uz.ini"), "-savedir", str(self.dir / "saves"), "-dfbridgelog", str(self.uz_log), "-nosound", "-noautoload", "-skill", "3",
              "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
              # close: -dfuitest opens the character sheet (menu 11) through Doom's own command, 3 s into play.
              "-dfuitest", "1" if self.mode == "close" else "0", "+dd_ui_test_menu", "11", "+logfile", "cleanload", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0",
              "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+bind", "p", "netevent df_character", "+map", f"DDT{GROUP:05d}"]
        if self.mode == "dead":
            uz += ["-dfloadtest", f"death:{self.dir / 'saves' / 'cleanload.zds'}"]
        df = ["-dfbridgelog", str(self.df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfcleanloadtest", str(self.views), self.mode,
              "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
        command = [sys.executable, QUIET, "--timeout", "200", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
                   "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
                   "--uzdoom-cwd", str(self.dir), "--log", str(self.launcher)]
        for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3")]:
            command += ["--mod", str(mod)]
        for arg in uz:
            command += ["--uzdoom-arg", arg]
        for arg in df:
            command += ["--dfu-arg", arg]
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self.close() if self.mode == "close" else self.dead()
        except Exception as e:  # noqa: BLE001  (report and stop the games)
            self.case(False, f"driver error: {e!r}")
        finally:
            if self.proc.poll() is None:
                subprocess.call(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.proc.wait()
        self.summary()

    def close(self):
        if not self.wait(self.views, r"armed level-up", 120):
            self.case(False, "the hook never armed a level-up (game not ready)")
            return
        time.sleep(0.5)
        start = self.states()[-1]
        shown = self.wait(self.views, rf"top {SHEET} sheet leveling True", 30)
        doom = Doom(self.launcher)
        time.sleep(1.0)
        size = re.findall(r"opened menu \d+ at (\d+)x(\d+)", read(self.uz_log))
        if size:
            doom.surface = (int(size[-1][0]), int(size[-1][1]))
        sheet = self.states()[-1]
        self.case(shown and sheet["level"] == start["level"] + 1 and sheet["pool"] > 0,
                  f"Doom's character key opened the level-up sheet (level {start['level']} -> {sheet['level']}, pool {sheet['pool']})")
        if not shown:
            return
        pool = sheet["pool"]
        closes_before = read(self.df_log).count("ui: closed")
        doom.press(VK_P)  # Doom's close key for this menu.
        kept = self.wait(self.df_log, r"Doom's close key kept the character sheet", 5)
        message = self.wait(self.views, r"top DaggerfallMessageBox sheet leveling True", 3)
        time.sleep(1.0)
        now = self.states()[-1]
        self.case(kept and message and now["leveling"] and now["pool"] == pool and read(self.df_log).count("ui: closed") == closes_before,
                  f"Doom's close key kept the sheet with Daggerfall's message and the {pool} points (now {now['top']}, pool {now['pool']})")
        doom.click(MESSAGE_CLICK)
        self.wait(self.views, rf"top {SHEET} [^\n]*\n?$", 3)
        stat = min(range(8), key=lambda i: start["stats"][i])
        doom.click(stat_button(stat))
        for _ in range(pool):
            doom.click(spinner_up(stat))
        spent = self.states()[-1]
        self.case(spent["pool"] == 0, f"clicks spent the pool on stat {stat} ({spent['pool']} left)")
        doom.press(VK_P)
        closed = self.wait(self.views, r"top DaggerfallHUD sheet leveling False[^\n]*\n?$", 6)
        time.sleep(1.0)
        end = self.states()[-1]
        expect = list(start["stats"])
        expect[stat] += pool
        self.case(closed and end["level"] == start["level"] + 1 and end["stats"] == expect,
                  f"with the points spent Doom's close key closed the sheet; level {end['level']}, stats {end['stats']} (expected {expect})")

    def dead(self):
        if not self.wait(self.views, r"armed level-up at level \d+ while dead", 150):
            self.case(False, "the player never died with the hook running")
            return
        lines = read(self.views).splitlines()
        armed_at = next(i for i, l in enumerate(lines) if "armed level-up" in l)
        saved = [s for s in (parse(l) for l in lines[:armed_at]) if s][-1]  # Nothing changes stats between the save and the death.
        kept = self.wait(self.views, rf"top {SHEET} sheet leveling True", 15)
        pending = next((s for s in self.states() if s["top"] == SHEET and s["leveling"]), None)
        self.case(kept and pending and pending["level"] == saved["level"] + 1,
                  f"the level-up sheet opened while dead, level raised to {pending and pending['level']}, pool {pending and pending['pool']}")
        loaded = self.wait(self.views, r"after load exit check", 120)
        after = re.search(r"after load: (.*)", read(self.views))
        exit_check = re.search(r"after load exit check: closes (\w+), stats ([\d,]+) -> ([\d,]+), level (\d+)", read(self.views))
        state = None
        if loaded:
            time.sleep(1.0)
            state = next((parse(l) for l in reversed(read(self.views).splitlines()) if parse(l)), None)
        self.case(self.wait(self.df_log, rf"a load closed Daggerfall's open windows, top was {SHEET}", 1),
                  "the load closed the sheet left open from before it")
        self.case(after and "sheet leveling False" in after.group(1) and "pending False" in after.group(1),
                  f"after the load the cached sheet holds no rollout ({after and after.group(1)})")
        self.case(exit_check and exit_check.group(1) == "True" and exit_check.group(2) == exit_check.group(3),
                  f"the sheet's Exit after the load closes and changes nothing ({exit_check and exit_check.group(0)})")
        self.case(state and state["top"] in ("DaggerfallHUD", "none") and state["level"] == saved["level"] and state["stats"] == saved["stats"]
                  and state["maxhp"] == saved["maxhp"],
                  f"after the load: top {state and state['top']}, level {state and state['level']} stats {state and state['stats']} maxhp {state and state['maxhp']}"
                  f" (saved: level {saved['level']} stats {saved['stats']} maxhp {saved['maxhp']})")
        self.case(self.wait(self.uz_log, r"load test: PASS", 15), "Doom's own load test passed (hp and position as saved)")

    def summary(self):
        for line in read(self.console).splitlines():
            if "Script error" in line or any(k in line for k in FATAL):
                print("uz", line[:200])
        kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
        print("Player.log exception kinds:", len(kinds), kinds[:6])
        bad = sum(not ok for ok, _ in self.results)
        print(f"RESULT clean_load {self.mode}: {len(self.results) - bad} passed, {bad} failed")


def check():
    runs = REVIEW / "test-check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "60" if mods else "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"check-{label}.ini"), "-nosound", "-noautoload", "-skill", "3", *(["-file", *mods] if mods else []), "+logfile", f"check-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1", "+wait 105;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "exit", code, "| E1M1", "E1M1" in body, "| bridge lines", sum("bridge" in l.lower() for l in body.splitlines()),
              "| script errors", sum("Script error" in l for l in body.splitlines()), "| fatal", sum(any(k in l for k in FATAL) for l in body.splitlines()))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-stdout"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "demo", "run", "check"))
ap.add_argument("mode", nargs="?", choices=("close", "dead"))
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "demo":
    write_demo()
elif args.command == "check":
    check()
else:
    Run(args.mode or "close").go()
