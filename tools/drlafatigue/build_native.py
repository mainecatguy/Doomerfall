"""Builds this worktree's UZDoom, bridge DLL and launcher (Release) into build folders already configured from it.

usage: build_native.py [uzdoom] [bridge] [launcher]
"""
import subprocess
import sys
from pathlib import Path

BUILD = Path(r"D:\dev\DoomDaggerfall-build")
TARGETS = {"uzdoom": "hitboxcheck", "bridge": "poisonrules-bridge", "launcher": "poisonrules-launcher"}
with open(BUILD / "drlafatigue-native.log", "a") as out:
    for target in sys.argv[1:] or list(TARGETS):
        tree = BUILD / TARGETS[target]
        # Configure again first: a source list changed.
        for step in (["cmake", str(tree)], ["cmake", "--build", str(tree), "--config", "Release", "--parallel", "6"]):
            out.write("== %s: %s\n" % (target, " ".join(step)))
            out.flush()
            rc = subprocess.call(step, stdout=out, stderr=subprocess.STDOUT)
            print(target, "exit", rc)
            if rc:
                sys.exit(rc)
