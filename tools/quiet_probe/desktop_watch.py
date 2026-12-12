"""Record every window that appears on the user's desktop, from any process, however brief.

Usage: python desktop_watch.py --seconds N [--stop-file FILE] LOGFILE

quiet_probe.py follows one command's process tree. A window can also come from a process outside the tree: packaged
apps are started by Windows, and a console program's window can belong to Windows Terminal. This watches everything.
Run it on the user's desktop (not through quiet_run). It opens no window itself.

Two detectors run side by side: a window event hook (show, uncloak, minimize end, foreground) and a 10 ms poll of all
top-level windows. Each line is one window: first time seen, how it was found, whether it was really on screen, pid,
program, command line, class and title. Windows already visible at the start are not logged. Titles of programs
outside FOCUS are left out, because they are the user's own. Ends after N seconds or when FILE exists.
"pid 0 (gone, thread N)" at each quiet_run start is csrss making the new private desktop: an empty window, never shown.
"""
import argparse
import ctypes
import os
import sys
import threading
import time
from ctypes import wintypes

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_probe as q  # noqa: E402

FOCUS = ("unity", "terminal", "console", "conhost", "cmd.exe", "powershell", "python", "uzdoom", "daggerfall")
CREATED = 0x8000  # only used to learn who owns a window that is gone before its show event arrives
EVENTS = (CREATED, 0x0003, 0x0017, 0x8002, 0x8018)  # and foreground, minimize end, show, uncloaked
OBJID_WINDOW = 0

q.kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                  ctypes.POINTER(wintypes.DWORD)]
q.kernel32.OpenThread.restype = wintypes.HANDLE
q.kernel32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
q.kernel32.GetProcessIdOfThread.argtypes = [wintypes.HANDLE]


def thread_pid(thread):
    handle = q.kernel32.OpenThread(0x0800, False, thread)  # THREAD_QUERY_LIMITED_INFORMATION
    if not handle:
        return 0
    pid = q.kernel32.GetProcessIdOfThread(handle)
    q.kernel32.CloseHandle(handle)
    return pid


def program(pid):
    handle = q.kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return "?"
    name, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    ok = q.kernel32.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size))
    q.kernel32.CloseHandle(handle)
    return name.value if ok else "?"


class Watch:
    def __init__(self, log):
        self.log, self.lock, self.windows = log, threading.Lock(), {}
        self.ready = threading.Event()
        self.created = {}  # hwnd -> (pid, program, class) noted when the window was made

    def write(self, text):
        self.log.write(f"{time.strftime('%H:%M:%S')}.{int(time.time() * 1000) % 1000:03d} {text}\n")
        self.log.flush()

    def see(self, hwnd, how, baseline=False, thread=0):
        """Logs a window the first time it is visible, and again if it only later gets on screen."""
        pid = q.window_pid(hwnd)
        made = None if pid else self.created.get(hwnd, (thread_pid(thread), "?", ""))
        key, shown = (hwnd, pid), q.on_screen(hwnd)
        with self.lock:
            before = self.windows.get(key)
            if before or before == shown:
                return
            self.windows[key] = shown
            if baseline:
                return
            path, cls = program(pid), q.window_text(q.user32.GetClassNameW, hwnd)
            if made:  # already gone
                pid, path, cls = made
                path, how = program(pid) if path == "?" else path, f"{how} (gone, thread {thread})"
            title = ascii(q.window_text(q.user32.GetWindowTextW, hwnd))
            focus = any(word in (path + cls).lower() for word in FOCUS)
            rect = wintypes.RECT()
            q.user32.GetWindowRect(hwnd, ctypes.byref(rect))
            self.write(f"{'ONSCREEN' if shown else 'offscreen'} {'FOCUS' if focus else 'other'} {how} hwnd {hwnd:#x} "
                       f"pid {pid} {path} class={cls!r} rect={q.rect_tuple(rect)} "
                       f"title={title if focus else '(not recorded)'}")

    def hook_thread(self):
        def on_event(_hook, event, hwnd, object_id, child_id, thread, _time):
            if hwnd and object_id == OBJID_WINDOW and not child_id and q.user32.GetAncestor(hwnd, q.GA_ROOT) in (
                    hwnd, None):  # None: the window is already gone
                if event == CREATED:
                    pid = q.window_pid(hwnd) or thread_pid(thread)
                    self.created[hwnd] = (pid, program(pid), q.window_text(q.user32.GetClassNameW, hwnd))
                else:
                    self.see(hwnd, f"event {event:#x}", thread=thread)

        proc = q.WinEventProc(on_event)
        for event in EVENTS:
            if not q.user32.SetWinEventHook(event, event, None, proc, 0, 0, q.WINEVENT_OUTOFCONTEXT):
                self.write(f"could not hook event {event:#x}")
        self.ready.set()
        msg = wintypes.MSG()
        while q.user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            q.user32.DispatchMessageW(ctypes.byref(msg))

    def poll(self, baseline=False):
        def visit(hwnd, _):
            if q.user32.IsWindowVisible(hwnd):
                self.see(hwnd, "poll", baseline)
            return True

        q.user32.EnumWindows(q.EnumWindowsProc(visit), 0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--stop-file")
    parser.add_argument("logfile")
    options = parser.parse_args()
    with open(options.logfile, "w", encoding="utf-8") as log:
        watch = Watch(log)
        watch.poll(baseline=True)
        threading.Thread(target=watch.hook_thread, daemon=True).start()
        watch.ready.wait()
        watch.write(f"watching; {len(watch.windows)} windows were already visible")
        end = time.monotonic() + options.seconds
        polls, longest, last = 0, 0.0, time.monotonic()
        while time.monotonic() < end and not (options.stop_file and os.path.exists(options.stop_file)):
            watch.poll()
            polls += 1
            longest, last = max(longest, time.monotonic() - last), time.monotonic()
            time.sleep(0.01)
        watch.write(f"done; {polls} polls, longest gap {longest * 1000:.0f} ms")


if __name__ == "__main__":
    main()
