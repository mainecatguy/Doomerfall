"""Tests for the paths that no safe real failure can reach (work/notes/20261203-224201.md):

  retry  - quiet_run's retry on a license failure (goal step 4), end to end through a quiet_run.py, with a stub
           ...\\Editor\\Unity.exe (stub_editor.cs) that fails with exit 21 and the editor's failure line.
  2d     - the old helper still holds the channel and an editor outside the lanes uses it: the preflight must stop
           nothing, must not launch, and must exit nonzero (goal step 2d). In-process, with faked process rows.

python tools/unity_license/retry_test.py --quiet-run <quiet_run.py> --out <dir> [retry] [2d]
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
    result = subprocess.run([CSC, "/nologo", f"/out:{exe}", source], capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"csc failed: {result.stdout}{result.stderr}")
    return exe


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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quiet-run")
    parser.add_argument("--out", required=True)
    parser.add_argument("tests", nargs="*", default=["retry", "2d"])
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if "2d" in args.tests:
        test_2d()
    if "retry" in args.tests:
        if not args.quiet_run:
            raise SystemExit("retry needs --quiet-run")
        test_retry(args)
    print(f"{'ALL PASSED' if not failures else 'FAILED: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
