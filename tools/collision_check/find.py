"""Prints the runtime group ids whose location names contain each argument (DungeonConverter --find-group), filtered.

Usage: python tools/collision_check/find.py <converter dll> <name> [<name> ...] [--kind TownCity]
"""
import subprocess
import sys

args = sys.argv[1:]
kind = None
if "--kind" in args:
    kind = args[args.index("--kind") + 1]
    del args[args.index("--kind"):args.index("--kind") + 2]
dll = args[0]
for name in args[1:]:
    out = subprocess.run(["dotnet", dll, "--find-group", name], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if kind is None or kind in line:
            print(line)
