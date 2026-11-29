"""The Find NPC window's mouse and keys (findnpc.py assemble first), without Daggerfall: plain Doom with the mod at a
normal window size, the window opened with three stand-in rows, then real window messages: move over the second row,
click it, and the pick sent back must be row 1 (counted from 0).

usage: quiet_run.py --timeout 60 --cwd <repo> -- python tools/find_npc/mouse.py
Writes run-mouse/result.txt in the review folder.
"""
import ctypes
import ctypes.wintypes as wt
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\find-npc-control")
RUN = REVIEW / "run-mouse"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
TEST_MARK = 0x8000
WM_MOUSEMOVE, WM_LDOWN, WM_LUP = 0x200, 0x201, 0x202
ZS = '''version "4.14"
class FNMouse : StaticEventHandler
{
	ui int ticks;

	override void UiTick()
	{
		if (gamestate != GS_LEVEL) return;
		++ticks;
		if (ticks == 35) Menu.SetMenu("DoomerfallFindNpcMenu");
		let m = DoomerfallFindNpcMenu(Menu.GetCurrentMenu());
		let e = DoomerfallFindNpcEvents(StaticEventHandler.Find("DoomerfallFindNpcEvents"));
		if (ticks == 50 && m)
		{
			e.labels.Clear();
			e.labels.Push("First Person - stand-in");
			e.labels.Push("Second Person - stand-in");
			e.labels.Push("Third Person - stand-in");
			e.listReady = true;
			m.text = ""; m.sentText = "";
			Console.Printf("FNROW %d %d %d %d", m.Left() + 20, m.ListTop() + m.LineHeight() * 3 / 2, Screen.GetWidth(), Screen.GetHeight());
		}
		if (ticks == 200) Console.Printf("FNEND open %d selected %d", m != null, m ? m.selected : -1);
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name.Left(10) == "ddfindpick") Console.Printf("FNPICK %s", e.Name);
	}
}
'''


def main():
    RUN.mkdir(parents=True, exist_ok=True)
    out = open(RUN / "result.txt", "w", buffering=1)
    log, harness = RUN / "log-mouse.txt", RUN / "mouse.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", ZS)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FNMouse" }\n')
    log.unlink(missing_ok=True)
    (RUN / "mouse.ini").unlink(missing_ok=True)
    read = lambda: log.read_text(errors="replace") if log.exists() else ""  # noqa: E731
    proc = subprocess.Popen([str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-nosound", "-noautoload", "-iwad", IWAD, "-config", str(RUN / "mouse.ini"),
                             "-file", str(REVIEW / "doomerfall.pk3"), str(harness), "+logfile", "mouse", "+vid_fullscreen", "0", "+win_w", "1280", "+win_h", "800",
                             "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "MAP01"],
                            cwd=RUN, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    user = ctypes.WinDLL("user32")
    user.PostMessageW.argtypes = (wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
    enum = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    try:
        end = time.time() + 30
        row = None
        while not row and time.time() < end and proc.poll() is None:
            row = re.search(r"FNROW (\d+) (\d+) (\d+) (\d+)", read())
            time.sleep(0.2)
        found = []

        def visit(hwnd, _):
            pid = wt.DWORD()
            user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == proc.pid and user.IsWindowVisible(hwnd) and not user.GetWindow(hwnd, 4):
                found.append(hwnd)
            return True

        user.EnumWindows(enum(visit), 0)
        if not row or not found:
            print("CASE FAIL the window opened with rows: row", row, "windows", found, file=out)
            return
        x, y, w, h = map(int, row.groups())
        rect = wt.RECT()
        user.GetClientRect(found[0], ctypes.byref(rect))
        cx, cy = x * rect.right // w, y * rect.bottom // h
        print("screen", w, h, "client", rect.right, rect.bottom, "click", cx, cy, file=out)
        where = cy << 16 | cx
        user.PostMessageW(found[0], WM_MOUSEMOVE, TEST_MARK, where)
        time.sleep(0.5)
        user.PostMessageW(found[0], WM_LDOWN, 1 | TEST_MARK, where)
        time.sleep(0.15)
        user.PostMessageW(found[0], WM_LUP, TEST_MARK, where)
        while "FNEND" not in read() and time.time() < end and proc.poll() is None:
            time.sleep(0.2)
        picked = re.findall(r"FNPICK (\S+)", read())
        ended = re.search(r"FNEND open (\d) selected (-?\d+)", read())
        print("CASE", "pass" if picked == ["ddfindpick:1"] and ended and ended.group(1) == "0" else "FAIL",
              f"a click on the second row picks it and closes the window: {picked}, {ended and ended.groups()}", file=out)
    finally:
        if proc.poll() is None:
            proc.kill()  # only the process this script started
            proc.wait()


main()
