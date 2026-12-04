"""Reproduces the Unity license failures on purpose and checks quiet_run's preflight fixes them (cases 6a-6d of the
unity-license goal; results in work/notes/20261203-221301.md).

python tools/unity_license/license_tests.py --quiet-run <quiet_run.py> --out <dir> CASE [CASE...]
CASE: state | a | b | c | d | ulf | stop:<pid>[,<pid>...]
Each case first clears the license channel (stops, by pid, the helper holding it: one this tool's preflight started,
or a pid named with stop:), then runs the editor without the preflight (expected to fail) and with it (expected to
succeed). stop: is only for pids the owner allowed us to stop. Never stops anything by name.
"""
import argparse
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unity_license as u  # noqa: E402

EDITOR = r"C:\Program Files\Unity\Hub\Editor\2019.4.41f2\Editor\Unity.exe"
PROJECT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "daggerfall-unity-master"))
GOOD = ("Serial number assigned to", "Exiting batchmode successfully")
BAD = u.FAILURE_LINES
started_helpers = set()  # helper pids that this run's preflights started (the only helpers it may stop unasked)


def state(tag=""):
    rows = u.processes()
    lanes = u.Lanes(rows)
    print(f"--- state {tag} {time.strftime('%H:%M:%S')}")
    for p in rows:
        if u.is_hub(p) or u.is_hub_helper(p) or u.is_old_helper(p) or u.is_running_editor(p):
            print(f"  pid {p['ProcessId']} parent {p['ParentProcessId']} {p['Name']}"
                  f"{' [' + u.channel() + ']' if u.serves_channel(p) else ''} lane={lanes.started_by_lane(p['ProcessId'])}"
                  f" {p['CommandLine'][-70:] if 'Licensing' in p['Name'] else ''}")
    lanes.close()
    print(f"  pipe {u.channel()} served: {u.pipe_exists()}", flush=True)
    return rows


def stop(pids):
    for pid in pids:
        print(f"  stopping pid {pid}", flush=True)
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    time.sleep(2)


def clear_channel(allowed=()):
    """Stops whatever serves the channel, if it is a helper started by package activation (ours) or allowed."""
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        rows = u.processes()
        lanes = u.Lanes(rows)
        # Only Hubs a lane started, or a pid the owner allowed; never another --silent Hub.
        lane_hubs = [p["ProcessId"] for p in rows if u.is_hub(p) and
                     (lanes.started_by_lane(p["ProcessId"]) or p["ProcessId"] in allowed)]
        lane_helpers = {p["ProcessId"] for p in rows if lanes.started_by_lane(p["ProcessId"])}
        lanes.close()
        if lane_hubs:
            print("  stopping hidden lane Hubs")
            stop(lane_hubs)
            continue
        holders = [p for p in rows if (u.is_hub_helper(p) and u.serves_channel(p)) or u.is_old_helper(p)]
        if not holders and not u.pipe_exists():
            return
        # Helpers this tool's own preflight started carry the package-activation start (no Hub parent) and this
        # run recorded them; otherwise only lane processes or allowed pids are stopped.
        ours = [p["ProcessId"] for p in holders if u.is_hub_helper(p) and
                (p["ProcessId"] in allowed or p["ProcessId"] in lane_helpers or p["ProcessId"] in started_helpers)]
        if ours:
            stop(ours)
        else:
            time.sleep(2)  # old helpers exit by themselves once their lane's editor is gone
    raise SystemExit("could not clear the license channel")


def editor(args, out, name, preflight=True, project=PROJECT, wait=True, extra=()):
    log = os.path.join(out, f"{name}.unity.log")
    if os.path.exists(log):
        os.remove(log)
    cmd = [sys.executable, args.quiet_run, "--timeout", "300", *extra] + ([] if preflight else ["--no-license-preflight"])
    cmd += ["--", EDITOR, "-quit", "-projectPath", project, "-logFile", log]
    print(f"  run {name}: {' '.join(cmd[1:])}", flush=True)
    handle = open(os.path.join(out, f"{name}.quiet_run.txt"), "w")
    proc = subprocess.Popen(cmd, stdout=handle, stderr=subprocess.STDOUT)
    proc.name, proc.log, proc.handle, proc.started = name, log, handle, time.time()
    if wait:
        finish(proc)
    return proc


def finish(proc):
    code = proc.wait()
    proc.handle.close()
    text = open(proc.log, encoding="utf-8", errors="replace").read() if os.path.exists(proc.log) else ""
    good = [line for line in text.splitlines() if any(g in line for g in GOOD)][:1]
    bad = [line for line in text.splitlines() if any(b in line for b in BAD)][:1]
    verdict = "LICENSED" if good and not bad else "UNLICENSED" if bad or code == u.LICENSE_FAILED else "UNKNOWN"
    print(f"  result {proc.name}: exit {code}, {verdict}, {time.time() - proc.started:.0f} s; "
          f"good={good[:1]} bad={bad[:1]}", flush=True)
    with open(os.path.join(os.path.dirname(proc.log), f"{proc.name}.quiet_run.txt"), encoding="utf-8",
              errors="replace") as h:
        for line in h:
            if "license preflight" in line:
                print("    " + line.rstrip()[:260])
                match = re.search(r"Hub's helper now holds \S+: pid (\d+)", line)
                if match:
                    started_helpers.add(int(match.group(1)))
    return code, verdict


def visible_windows(pids):
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32")
    found = []

    def visit(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and user32.IsWindowVisible(hwnd):
            title = ctypes.create_unicode_buffer(200)
            user32.GetWindowTextW(hwnd, title, 200)
            found.append((pid.value, title.value))
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(visit), 0)
    return found


def wait_for(predicate, seconds, what):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate(u.processes()):
            return True
        time.sleep(1)
    print(f"  timed out waiting for {what}")
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quiet-run", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--project2", help="a second project for case d (two editors cannot open one project)")
    parser.add_argument("cases", nargs="+")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    allowed = set()
    for case in args.cases:
        print(f"===== case {case} {time.strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
        if case.startswith("stop:"):
            pids = [int(x) for x in case[5:].split(",")]
            allowed.update(pids)
            stop(pids)
            state("after stop")
        elif case == "state":
            state()
        elif case.startswith("plain"):  # one editor run with the preflight, touching nothing first
            editor(args, args.out, case)
            state("end")
        elif case == "openhub":  # a Start-menu style Hub launch, touching nothing first
            subprocess.run(["explorer.exe", rf"shell:AppsFolder\{u.HUB_FAMILY}!{u.HUB_APP_ID}"])
            time.sleep(12)
            rows = state("after a Start-menu style Hub launch")
            hubs = {p["ProcessId"] for p in rows if u.is_hub(p)}
            print(f"  visible Hub windows on the user's desktop: {visible_windows(hubs)}", flush=True)
        elif case.startswith("hubopen"):  # hubopen-without / hubopen-with: does the user's Hub launch show a window?
            clear_channel(allowed)
            editor(args, args.out, case, preflight=case.endswith("-with"))
            state("after the editor run")
            subprocess.run(["explorer.exe", rf"shell:AppsFolder\{u.HUB_FAMILY}!{u.HUB_APP_ID}"])
            time.sleep(12)
            rows = state("after a Start-menu style Hub launch")
            hubs = {p["ProcessId"] for p in rows if u.is_hub(p)}
            print(f"  visible Hub windows on the user's desktop: {visible_windows(hubs)}", flush=True)
        elif case in ("a", "ulf"):
            clear_channel(allowed)
            state("cleared")
            editor(args, args.out, f"{case}-without", preflight=False)
            if case == "a":
                state("after the run without preflight")
                editor(args, args.out, "a-with")
            state("end")
        elif case == "b":
            clear_channel(allowed)
            first = editor(args, args.out, "b-without", preflight=False, wait=False)
            if wait_for(lambda rows: any(u.is_old_helper(p) for p in rows), 120, "the editor's own helper"):
                state("old helper up")
                editor(args, args.out, "b-with")
            finish(first)
            state("end")
        elif case == "c":
            clear_channel(allowed)
            hub = subprocess.Popen([sys.executable, args.quiet_run, "--timeout", "200", "--", "unityhub.exe"],
                                   stdout=open(os.path.join(args.out, "c-hub.quiet_run.txt"), "w"),
                                   stderr=subprocess.STDOUT)
            wait_for(lambda rows: any(u.is_hub(p) for p in rows) and u.pipe_exists(), 60, "the hidden Hub")
            state("hidden Hub up")
            editor(args, args.out, "c-without", preflight=False)
            state("after the run without preflight")
            if hub.poll() is not None:
                print("  hidden Hub lane ended; starting another")
                hub = subprocess.Popen([sys.executable, args.quiet_run, "--timeout", "200", "--", "unityhub.exe"],
                                       stdout=open(os.path.join(args.out, "c-hub2.quiet_run.txt"), "w"),
                                       stderr=subprocess.STDOUT)
                wait_for(lambda rows: any(u.is_hub(p) for p in rows), 60, "the hidden Hub")
            editor(args, args.out, "c-with")
            print(f"  hidden Hub lane exit: {hub.wait()}")
            state("end")
        elif case == "d":
            clear_channel(allowed)
            runs = [editor(args, args.out, "d-without-1", preflight=False, wait=False)]
            time.sleep(0.5)
            runs.append(editor(args, args.out, "d-without-2", preflight=False, wait=False, project=args.project2))
            for proc in runs:
                finish(proc)
            clear_channel(allowed)
            state("cleared")
            runs = [editor(args, args.out, "d-with-1", wait=False)]
            time.sleep(0.5)
            runs.append(editor(args, args.out, "d-with-2", wait=False, project=args.project2))
            for proc in runs:
                finish(proc)
            state("end")


if __name__ == "__main__":
    main()
