"""Answer windows: Doom's close key must not skip a window that needs an answer (paired run).

usage: answer_windows.py assemble | run answer | run cancel | run plain | check
assemble: scripts/play/install.py into the review folder (this worktree's builds, fresh data), plus play-answer.bat.
run answer: outside Privateer's Hold with DRLA. Doom's -dfuitest opens the character sheet; Daggerfall's -dfanswertest
  puts a Yes/No box (AllowCancel false, as a quest's question) on it. The driver presses C (Doom's close key): the box
  and sheet must stay. Then Y answers the box (as in Daggerfall), and C closes the menu.
run plain: the same box with buttons but not marked as a quest or court box: C must close everything.
run cancel: the same box with AllowCancel true (a question Daggerfall lets you cancel). C must close everything.
run guilty | run verdict | run found: the real court window (a crime set, no gold, so the sentence is prison days) over the sheet.
  guilty: C on the guilty question (kept), G, C during the prison countdown (kept), then the player is released.
  found: N, D with the failed-debate branch forced (FoundGuiltyCourt): the "found guilty" text, then prison. C on the text closes it;
    the court stays (log "kept the court window"), the prison countdown runs, the player is released.
  verdict: N, D (pleads not guilty and debates), C on the verdict text (closes it; the court stays), then released.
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
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\answer-windows")
BUILD_DIR = Path(r"D:\dev\DoomDaggerfall-build\answer-windows")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
TEST_MARK = 0x8000
VK_C = 0x43
VK_Y = 0x59
VK_G, VK_N, VK_D = 0x47, 0x4E, 0x44


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "play" / "install.py"), str(REVIEW), "--build-dir", str(BUILD_DIR)])
    play = (REVIEW / "play.bat").read_text()
    demo = play.replace("--dfu-arg -dfflow", "--dfu-arg -dfanswertest --dfu-arg \"%HERE%run\\answer.log\" --dfu-arg answer --dfu-arg -dfflow", 1)
    note = ("@echo off\r\nrem Answer windows demo. Choose New Game (or load a save), press C to open the character sheet: a Yes/No box\r\n"
            "rem opens on it. press C (Doom's close key): nothing happens, the box needs an answer. Click Yes or No (or press Y/N),\r\n"
            "rem then C closes the sheet.\r\n")
    body = demo.split("\n", 1)[1] if demo.startswith("@echo off") else demo
    (REVIEW / "play-answer.bat").write_text(note + body, newline="")
    print("assembled", REVIEW)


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
        self.uz_log, self.df_log, self.console = self.dir / "uz.log", self.dir / "df.log", self.dir / "log-answer.txt"
        self.launcher, self.views = self.dir / "launcher.log", self.dir / "answer.log"
        self.results = []

    def case(self, ok, what):
        self.results.append((bool(ok), what))
        print("CASE", "pass" if ok else "FAIL", what)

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
        for path in (self.uz_log, self.df_log, self.console, self.launcher, self.views):
            path.unlink(missing_ok=True)
        uz = ["-noactivate", "-config", str(self.dir / "uz.ini"), "-savedir", str(self.dir / "saves"), "-dfbridgelog", str(self.uz_log), "-nosound", "-noautoload", "-skill", "3",
              "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
              "-dfuitest", "1", "+dd_ui_test_menu", "11", "+logfile", "answer", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0",
              "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+bind", "c", "netevent df_character", "+map", f"DDT{GROUP:05d}"]
        df = ["-dfbridgelog", str(self.df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfanswertest", str(self.views), {"guilty": "court", "verdict": "court", "found": "courtfound"}.get(self.mode, self.mode),
              "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
        command = [sys.executable, QUIET, "--timeout", "300", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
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
            self.scenario()
        except Exception as e:  # noqa: BLE001  (report and stop the games)
            self.case(False, f"driver error: {e!r}")
        finally:
            if self.proc.poll() is None:
                subprocess.call(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.proc.wait()
        self.summary()

    def tops(self):
        return re.findall(r"top (\S+)", read(self.views))

    def released(self, seconds):
        """The player is released: no crime, not in prison, the court window gone (the sheet is on top again)."""
        return self.wait(self.views, r"top DaggerfallCharacterSheetWindow crime=None prison=False", seconds)

    def court(self, doom):
        if not self.wait(self.views, r"court pushed", 120):
            self.case(False, "the court window never opened (game not ready)")
            return
        doom = Doom(self.launcher)
        time.sleep(2.0)
        self.case(self.tops()[-1] == "DaggerfallMessageBox" and "crime=High_Treason" in read(self.views), f"the guilty question is on top ({self.tops()[-1]})")
        doom.press(VK_C)
        time.sleep(1.0)
        self.case(self.wait(self.df_log, r"kept a window that needs an answer", 5) and self.tops()[-1] == "DaggerfallMessageBox"
                  and not re.search(r"menu \d+ closed, reason", read(self.df_log)), f"close key left the guilty question open (top {self.tops()[-1]})")
        if self.mode == "guilty":
            doom.press(VK_G)
            self.case(self.wait(self.views, r"top DaggerfallCourtWindow crime=High_Treason prison=True", 10), "Guilty started the prison countdown")
            doom.press(VK_C)
            time.sleep(1.0)
            self.case(self.wait(self.df_log, r"kept the court window", 5) and self.tops()[-1] == "DaggerfallCourtWindow" and "prison=True" in read(self.views).splitlines()[-1],
                      f"close key during the countdown kept the court window and the prison (top {self.tops()[-1]})")
        elif self.mode == "found":
            doom.press(VK_N)
            time.sleep(1.0)
            doom.press(VK_D)
            time.sleep(1.5)
            self.case(self.tops()[-1] == "DaggerfallMessageBox" and "crime=High_Treason" in read(self.views), f"the found-guilty text is on top ({self.tops()[-1]})")
            doom.press(VK_C)
            time.sleep(1.0)
            self.case(self.wait(self.df_log, r"kept the court window", 5) and self.tops()[-1] == "FoundGuiltyCourt"
                      and not re.search(r"menu \d+ closed, reason", read(self.df_log)), f"close key closed the text, then kept the court window (top {self.tops()[-1]})")
            self.case(self.wait(self.views, r"top FoundGuiltyCourt crime=High_Treason prison=True", 10), "the prison countdown started after the text closed")
        else:
            doom.press(VK_N)
            time.sleep(1.0)
            doom.press(VK_D)
            time.sleep(1.5)
            self.case(self.tops()[-1] == "DaggerfallMessageBox", f"a verdict text is on top ({self.tops()[-1]})")
            doom.press(VK_C)
            time.sleep(1.0)
            self.case(self.tops()[-1] != "DaggerfallMessageBox" and not re.search(r"menu \d+ closed, reason", read(self.df_log)),
                      f"close key closed the verdict text only (top {self.tops()[-1]})")
        self.case(self.released(240), "the sentence was carried out and the player was released (crime cleared, court closed)")
        print("  prison seen:", "prison=True" in read(self.views))

    def scenario(self):
        if self.mode in ("guilty", "verdict", "found"):
            return self.court(None)
        if not self.wait(self.views, r"pushed box", 120):
            self.case(False, "the box never opened on the sheet (game not ready)")
            return
        doom = Doom(self.launcher)
        time.sleep(1.5)
        self.case(self.tops()[-1] == "DaggerfallMessageBox", f"the Yes/No box is on top ({self.tops()[-1]})")
        doom.press(VK_C)  # Doom's close key for this menu.
        time.sleep(1.0)
        if self.mode == "answer":
            kept = self.wait(self.df_log, r"Doom's close key kept a window that needs an answer", 5)
            self.case(kept and self.tops()[-1] == "DaggerfallMessageBox" and not re.search(r"menu \d+ closed, reason", read(self.df_log)),
                      f"Doom's close key left the box open (top {self.tops()[-1]})")
            doom.press(VK_Y)
            self.case(self.wait(self.views, r"answered Yes", 5), "Y answered the box as in Daggerfall")
            time.sleep(1.0)
            self.case(self.tops()[-1] == "DaggerfallCharacterSheetWindow", f"after the answer the sheet is on top ({self.tops()[-1]})")
            doom.press(VK_C)
            self.case(self.wait(self.df_log, r"menu \d+ closed, reason", 6), "then Doom's close key closed the menu")
        else:
            self.case(self.wait(self.df_log, r"menu \d+ closed, reason", 6) and self.tops()[-1] == "DaggerfallHUD",
                      f"a box that is not a mandatory answer (cancelable, or plain buttons) did not stop Doom's close key (top {self.tops()[-1]})")

    def summary(self):
        for line in read(self.console).splitlines():
            if "Script error" in line or any(k in line for k in FATAL):
                print("uz", line[:200])
        bad = sum(not ok for ok, _ in self.results)
        print(f"RESULT answer_windows {self.mode}: {len(self.results) - bad} passed, {bad} failed")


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
ap.add_argument("command", choices=("assemble", "run", "check"))
ap.add_argument("mode", nargs="?", choices=("answer", "cancel", "plain", "guilty", "verdict", "found"))
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "check":
    check()
else:
    Run(args.mode or "answer").go()
