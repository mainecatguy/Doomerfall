"""Shows how the exact exterior's reach flood got into a face (DD_EXACT_REACH_TRACE), for one group conversion.

Usage: python tools/collision_check/reach_trace.py <DungeonConverter.dll> <group> <face>,<layer> <work dir> [x,y]
Face ids come from --exact-debug-at (the optional x,y prints the faces there too).
"""
import os
import subprocess
import sys

dll, group, trace, work = sys.argv[1:5]
env = dict(os.environ, DD_EXACT_REACH_TRACE=trace)
env.pop("DD_GRID_SHAPE", None)
cmd = ["dotnet", dll, "--group", group, "--ddt", os.path.join(work, "g.ddt"), "--out", work]
if len(sys.argv) > 5:
    cmd += ["--exact-debug-at", sys.argv[5]]
out = subprocess.run(cmd, capture_output=True, text=True, env=env).stdout
for line in out.splitlines():
    if line.startswith(("reach trace", "debug at")):
        print(line[:300])
