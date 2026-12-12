"""Start Hub's helper through a unity_license.py on a spare pipe name, report it, and stop it by pid.

Usage: python popup_probe.py FOLDER_OF_UNITY_LICENSE
Run desktop_watch.py beside it to see whether the helper's console shows. The spare name (Unity-LicenseClient-DDProbe)
keeps it away from the pipe that real builds use. work/notes/20261212-ipc-popup.md has the results.
"""
import sys
import time

sys.path.insert(0, sys.argv[1])
import unity_license as u  # noqa: E402

u.channel = lambda: "Unity-LicenseClient-DDProbe"
before = {p["ProcessId"] for p in u.processes()}
print("module", u.__file__, "started", u.start_hub_helper())
mine, deadline = [], time.monotonic() + 15
while not mine and time.monotonic() < deadline:
    time.sleep(0.5)
    mine = [p for p in u.processes() if u.is_hub_helper(p) and u.serves_channel(p) and p["ProcessId"] not in before]
time.sleep(3)
for p in mine:
    print("helper", u.describe(p), "pipe served", u.pipe_exists())
    u.stop(p["ProcessId"], "started by this probe")
sys.exit(0 if mine else 1)
