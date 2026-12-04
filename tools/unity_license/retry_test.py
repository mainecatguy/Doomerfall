"""Tests for the paths that no safe real failure can reach (work/notes/20261203-224201.md):

  retry  - quiet_run's retry on a license failure (goal step 4), end to end through a quiet_run.py, with a stub
           ...\\Editor\\Unity.exe (stub_editor.cs) that fails with exit 21 and the editor's failure line.
  2d     - the old helper still holds the channel and an editor outside the lanes uses it: the preflight must stop
           nothing, must not launch, and must exit nonzero (goal step 2d). In-process, with faked process rows.

  hubs   - the hidden-Hub cleanup after an editor run stops only a Hub proven to be this run's (new since the launch
           and on this run's private desktop), never an unrelated --silent Hub with matching or prefix arguments.

  jobhub - a Hub-named process left in the lane's job after the editor exits is ended and quiet_run returns the
           editor's code at once, also with quiet_run nested inside another quiet_run.

  bare   - a bare `Unity.exe` found on PATH, with --cwd and a relative -logFile, gets the preflight and the retry.

python tools/unity_license/retry_test.py --quiet-run <quiet_run.py> --out <dir> [retry] [2d] [hubs] [bare] [jobhub]
The retry runs use the real preflight, so they touch the real license channel exactly as an editor launch would.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unity_license as u  # noqa: E402

CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
failures = []


def check(name, condition, detail=""):
    print(f"  {'PASS' if condition else 'FAIL'} {name}{': ' + detail if detail and not condition else ''}", flush=True)
    if not condition:
        failures.append(name)


def build_stub(out):
    editor_dir = os.path.join(out, "stub", "Editor")
    os.makedirs(editor_dir, exist_ok=True)
    exe = os.path.join(editor_dir, "Unity.exe")
    source = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stub_editor.cs")
    for target in (exe, os.path.join(editor_dir, "Unity Hub.exe")):
        result = subprocess.run([CSC, "/nologo", f"/out:{target}", source], capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(f"csc failed: {result.stdout}{result.stderr}")
    return exe


def jobhub_inner(quiet_run_path, exe, variant, result_file):
    """Runs the stub editor (mode ok-hub: it leaves a Hub-named child in the job) through the real quiet_run.run()
    and JobProcess, with EditorWatch as the tick. The ownership cleanup is switched off here, so the Hub stays in the
    job, as a Hub that escapes the proof would. variant 'old' does what the earlier module did (process.terminate()).
    Writes '<exit code> <seconds>' to result_file."""
    import importlib.util
    import time
    import types
    spec = importlib.util.spec_from_file_location("quiet_run_under_test", quiet_run_path)
    qr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(qr)
    ul = qr.unity_license  # the module copy next to that quiet_run
    ul.stop_editor_hubs = lambda *a: None
    if variant == "old":
        def old_call(self, process):
            if not process.main_running() and not self.checked_hubs:
                self.checked_hubs = True
                if ul.report_job_hubs(process.job_pids()):
                    process.terminate()
        ul.EditorWatch.__call__ = old_call
    with open(os.path.join(os.path.dirname(exe), "stub_mode.txt"), "w") as h:
        h.write("ok-hub")
    command = [exe, "-quit", "-logFile", result_file + ".log"]
    options = types.SimpleNamespace(timeout=60, cwd=None, user_desktop=False, sound=False, no_license_preflight=False)
    started = time.monotonic()
    code = qr.run(command, options, ul.EditorWatch(None, command))
    with open(result_file, "w") as h:
        h.write(f"{code} {time.monotonic() - started:.1f}")


def test_jobhub(args):
    """A Hub-named process left in the lane's job after the editor exits: quiet_run must end it and return the
    editor's own exit code at once (not 124 at the timeout, not a hang), also when quiet_run itself runs inside
    another quiet_run's job (a NULL job handle then means that outer job)."""
    exe = build_stub(args.out)
    variants = ["new"] + (["old"] if args.with_old else [])
    for variant in variants:
        for nested in (False, True):
            name = f"jobhub-{variant}{'-nested' if nested else ''}"
            result_file = os.path.join(args.out, f"{name}.result")
            if os.path.exists(result_file):
                os.remove(result_file)
            inner = [sys.executable, os.path.abspath(__file__), "--out", args.out, "_jobhub_inner", args.quiet_run,
                     exe, variant, result_file]
            cmd = ([sys.executable, args.quiet_run, "--timeout", "100", "--"] if nested else []) + inner
            print(f"run {name}", flush=True)
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=150)
                output = proc.stdout + proc.stderr
            except subprocess.TimeoutExpired:  # subprocess.run has already stopped the child it started
                output = "test driver: no result within 150 s"
            for line in output.splitlines():
                if "Traceback" in line or "Error" in line or "inside this lane's job" in line:
                    print("    " + line[:240])
            got = open(result_file).read().split() if os.path.exists(result_file) else ["none", "0"]
            left = [p["ProcessId"] for p in u.processes()
                    if u.is_hub(p) and os.path.dirname(exe).lower() in p["ExecutablePath"].lower()]
            print(f"    result: exit {got[0]} after {got[1]} s; stand-in Hubs left: {left}")
            expect_ok = variant == "new"
            ok = got[0] == "0" and float(got[1]) < 40 and not left
            check(f"{name}: {'exit 0 well before the 60 s timeout, Hub ended' if expect_ok else 'old code shown'}",
                  ok if expect_ok else True, f"exit {got[0]} after {got[1]} s, left {left}")
            # Nothing is stopped here: the stand-in Hub lives in the inner quiet_run's job (and, nested, the outer
            # one's), which ends it; failing that it exits by itself after 120 s. 'left' is only reported.


def stub_run(args, exe, mode, name, preflight=True):
    editor_dir = os.path.dirname(exe)
    with open(os.path.join(editor_dir, "stub_mode.txt"), "w") as h:
        h.write(mode)
    count_file = os.path.join(editor_dir, "stub_count.txt")
    if os.path.exists(count_file):
        os.remove(count_file)
    log = os.path.join(args.out, f"{name}.log")
    cmd = [sys.executable, args.quiet_run, "--timeout", "60"] + ([] if preflight else ["--no-license-preflight"])
    cmd += ["--", exe, "-quit", "-projectPath", args.out, "-logFile", log]
    print(f"run {name}: {' '.join(cmd[1:])}", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stdout + result.stderr
    with open(os.path.join(args.out, f"{name}.quiet_run.txt"), "w") as h:
        h.write(output)
    for line in output.splitlines():
        print("    " + line[:240])
    runs = int(open(count_file).read()) if os.path.exists(count_file) else 0
    return result.returncode, runs, output


def test_retry(args):
    exe = build_stub(args.out)
    print(f"stub editor: {exe} (is_editor: {u.is_editor([exe])})")
    check("stub counts as an editor", u.is_editor([exe]))

    code, runs, out = stub_run(args, exe, "fail-once", "fail-once-without", preflight=False)
    check("without preflight: a license failure is final (exit 21, one launch)", code == 21 and runs == 1,
          f"exit {code}, launches {runs}")

    code, runs, out = stub_run(args, exe, "fail-once", "fail-once-with")
    check("with preflight: retried once and succeeded (exit 0, two launches)", code == 0 and runs == 2,
          f"exit {code}, launches {runs}")
    check("with preflight: the preflight ran before each launch", out.count("license preflight: took") == 2)
    check("with preflight: logged the retry", "running the preflight again and retrying once" in out)

    code, runs, out = stub_run(args, exe, "fail-always", "fail-always-with")
    check("still failing after the retry: original exit code, two launches", code == 21 and runs == 2,
          f"exit {code}, launches {runs}")
    check("still failing after the retry: findings printed", "still unlicensed after the retry" in out and
          "Findings:" in out)

    code, runs, out = stub_run(args, exe, "ok", "ok-with")
    check("licensed: one launch, no retry", code == 0 and runs == 1 and "retrying" not in out,
          f"exit {code}, launches {runs}")


def test_bare(args):
    """Builds often start the editor as a bare `Unity.exe` found on PATH, with --cwd and a relative -logFile
    (scripts/overnight/check.ps1). The preflight must still run, and the retry must read the log in --cwd. The stub
    writes the failure line but exits 1, so only the log can show the failure."""
    exe = build_stub(args.out)
    editor_dir = os.path.dirname(exe)
    work = os.path.join(args.out, "bare-cwd")
    os.makedirs(os.path.join(work, "Logs"), exist_ok=True)
    env = dict(os.environ, PATH=editor_dir + os.pathsep + os.environ.get("PATH", ""))
    real = os.environ["PATH"]
    os.environ["PATH"] = env["PATH"]
    try:
        check("bare: Unity.exe on PATH counts as the editor", u.is_editor(["Unity.exe"]),
              u.resolve_program("Unity.exe"))
        check("bare: Unity (no .exe) counts too", u.is_editor(["Unity"]))
    finally:
        os.environ["PATH"] = real
    check("bare: DaggerfallUnity.exe does not", not u.is_editor(["DaggerfallUnity.exe"]))
    check("bare: relative -logFile is read in --cwd",
          u.log_file(["Unity.exe", "-logFile", r"Logs\x.log"], work) == os.path.normpath(os.path.join(work, "Logs",
                                                                                                         "x.log")))
    for preflight in (False, True):
        name = f"bare-{'with' if preflight else 'without'}"
        with open(os.path.join(editor_dir, "stub_mode.txt"), "w") as h:
            h.write("fail-once-1")
        count_file = os.path.join(editor_dir, "stub_count.txt")
        if os.path.exists(count_file):
            os.remove(count_file)
        cmd = [sys.executable, args.quiet_run, "--timeout", "60", "--cwd", work] + \
            ([] if preflight else ["--no-license-preflight"]) + \
            ["--", "Unity.exe", "-quit", "-logFile", rf"Logs\{name}.log"]
        print(f"run {name} (from {os.getcwd()}): {' '.join(cmd[1:])}", flush=True)
        result = subprocess.run(cmd, capture_output=True, text=True, env=env)
        output = result.stdout + result.stderr
        for line in output.splitlines():
            if "took" not in line and "released" not in line:
                print("    " + line[:240])
        runs = int(open(count_file).read()) if os.path.exists(count_file) else 0
        if preflight:
            check("bare with preflight: preflight ran, failure seen in the --cwd log, retried, exit 0",
                  result.returncode == 0 and runs == 2 and "license preflight: took" in output and
                  "running the preflight again and retrying once" in output, f"exit {result.returncode}, {runs} runs")
        else:
            check("bare without preflight: failure is final (exit 1, one launch)",
                  result.returncode == 1 and runs == 1, f"exit {result.returncode}, {runs} runs")


def test_2d():
    print("2d: old helper holds the channel, an editor outside the lanes is running", flush=True)
    old_helper = {"ProcessId": 900001, "ParentProcessId": 900002, "Name": "Unity.Licensing.Client.exe",
                  "ExecutablePath": r"C:\Program Files\Unity\Hub\Editor\2019.4.41f2\Editor\Data\Resources\Licensing"
                                    r"\Client\Unity.Licensing.Client.exe",
                  "CommandLine": f"Unity.Licensing.Client.exe --namedPipe {u.channel()}"}
    outside_editor = {"ProcessId": 900002, "ParentProcessId": 4, "Name": "Unity.exe",
                      "ExecutablePath": r"C:\Program Files\Unity\Hub\Editor\2019.4.41f2\Editor\Unity.exe",
                      "CommandLine": "Unity.exe -projectPath D:\\owner"}
    stopped, launched = [], []
    real = (u.processes, u.stop, u.OLD_HELPER_WAIT, u.start_hub_helper, u.start_hub)
    u.processes = lambda: [dict(old_helper), dict(outside_editor)]
    u.stop = lambda pid, why: stopped.append(pid)
    u.start_hub_helper = lambda: launched.append("helper") or True
    u.start_hub = lambda: launched.append("hub")
    u.OLD_HELPER_WAIT = 0
    try:
        code = u.run_editor([outside_editor["ExecutablePath"], "-quit"], lambda tick: launched.append("editor") or 0)
    finally:
        u.processes, u.stop, u.OLD_HELPER_WAIT, u.start_hub_helper, u.start_hub = real
    check("2d: exits nonzero", code == u.LICENSE_FAILED, f"exit {code}")
    check("2d: stops nothing", not stopped, f"stopped {stopped}")
    check("2d: launches nothing (no editor, no helper, no Hub)", not launched, f"launched {launched}")

    print("2d control: the same, but the editor is gone; the old helper is stopped and Hub's helper started")
    state = {"stopped": False, "started": False}
    hub_helper = {"ProcessId": 900003, "ParentProcessId": 900004, "Name": "Unity.Licensing.Client.exe",
                  "ExecutablePath": u.HUB_HELPER_DEFAULT, "CommandLine": f"x --namedPipe {u.channel()}"}

    def rows():
        if state["started"]:
            return [dict(hub_helper)]
        return [] if state["stopped"] else [dict(old_helper)]

    stopped, launched = [], []
    u.processes = rows
    u.stop = lambda pid, why: stopped.append(pid) or state.update(stopped=True)
    u.start_hub_helper = lambda: state.update(started=True) or True
    u.start_hub = lambda: launched.append("hub")
    u.OLD_HELPER_WAIT = 0
    real_pipe = u.pipe_exists
    u.pipe_exists = lambda: state["started"]
    try:
        ok, findings = u.preflight()
    finally:
        u.processes, u.stop, u.OLD_HELPER_WAIT, u.start_hub_helper, u.start_hub = real
        u.pipe_exists = real_pipe
    check("2d control: preflight ok", ok, str(findings))
    check("2d control: stopped exactly the old helper", stopped == [900001], f"stopped {stopped}")
    check("2d control: started Hub's helper, not Hub", state["started"] and not launched, f"{state} {launched}")


def test_hubs():
    """The hidden-Hub cleanup stops a Hub only with proof that this run's editor started it (new since the launch
    snapshot, and on this run's own private desktop). A --silent Hub that merely carries the same arguments, which
    AGENTS.md's relative build command gives every lane and the owner, is left alone."""
    print("hubs: the post-editor Hub cleanup stops only a Hub proven to be this run's", flush=True)
    hub = r"C:\Program Files\WindowsApps\UnityTechnologies.UnityHub_4.0.2.65535_x64__2vrhnee42bhxm\app\Unity Hub.exe"
    editor = r"C:\Program Files\Unity\Hub\Editor\2019.4.41f2\Editor\Unity.exe"
    relative = [editor, "-projectPath", "daggerfall-unity-master", "-logFile",
                "daggerfall-unity-master/Logs/cli-build.log"]

    def hub_row(pid, args, created=7):
        return {"ProcessId": pid, "ParentProcessId": 900100, "Name": "Unity Hub.exe", "ExecutablePath": hub,
                "Created": created, "CommandLine": f'"{hub}" "--" "--silent" "--" ' + " ".join(f'"{a}"' for a in args)}

    cases = [
        # (name, rows, before, command, our desktop, pids proven on our desktop, expected stopped)
        ("unrelated Hub, identical relative arguments (another lane or the owner)",
         [hub_row(900101, relative[1:])], set(), relative, "quiet-run-900200", set(), []),
        ("unrelated Hub, our -projectPath is a prefix of its path, no -logFile",
         [hub_row(900105, ["-projectPath", r"D:\dev\proj-long"])], set(),
         [editor, "-projectPath", r"D:\dev\proj"], "quiet-run-900200", set(), []),
        ("unrelated Hub, user-desktop run (no private desktop)",
         [hub_row(900109, relative[1:])], set(), relative, None, set(), []),
        ("Hub on our desktop but already running before the launch",
         [hub_row(900113, relative[1:])], {(900113, 7)}, relative, "quiet-run-900200", {900113}, []),
        ("same pid as before but a new process (pid reuse)",
         [hub_row(900117, relative[1:], created=8)], {(900117, 7)}, relative, "quiet-run-900200", {900117}, [900117]),
        ("Hub this run's editor started: new and on our desktop",
         [hub_row(900121, relative[1:])], set(), relative, "quiet-run-900200", {900121}, [900121]),
    ]
    real = (u.processes, u.stop, u.on_desktop, u.time.sleep)
    try:
        for name, rows, before, command, desktop, proven, expected in cases:
            stopped = []
            u.processes = lambda rows=rows: [dict(r) for r in rows]
            u.stop = lambda pid, why: stopped.append(pid)
            u.on_desktop = lambda pid, d, proven=proven, desktop=desktop: bool(d) and d == desktop and pid in proven
            u.time.sleep = lambda s: None
            u.stop_editor_hubs(command, before, desktop)
            check(f"hubs: {name}", stopped == expected, f"stopped {stopped}, expected {expected}")
    finally:
        u.processes, u.stop, u.on_desktop, u.time.sleep = real
    # The real proof on fake pids (no such process, no window): never proven.
    check("hubs: real on_desktop never proves a process that does not exist",
          not u.on_desktop(900125, "quiet-run-900200"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quiet-run")
    parser.add_argument("--out", required=True)
    parser.add_argument("--with-old", action="store_true", help="jobhub: also run the earlier module's behaviour")
    parser.add_argument("tests", nargs="*", default=["retry", "2d", "hubs", "bare", "jobhub"])
    args = parser.parse_args()
    if args.tests and args.tests[0] == "_jobhub_inner":
        jobhub_inner(*args.tests[1:5])
        return
    os.makedirs(args.out, exist_ok=True)
    if "hubs" in args.tests:
        test_hubs()
    if "2d" in args.tests:
        test_2d()
    if "retry" in args.tests:
        if not args.quiet_run:
            raise SystemExit("retry needs --quiet-run")
        test_retry(args)
    if "bare" in args.tests:
        if not args.quiet_run:
            raise SystemExit("bare needs --quiet-run")
        test_bare(args)
    if "jobhub" in args.tests:
        if not args.quiet_run:
            raise SystemExit("jobhub needs --quiet-run")
        test_jobhub(args)
    print(f"{'ALL PASSED' if not failures else 'FAILED: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
