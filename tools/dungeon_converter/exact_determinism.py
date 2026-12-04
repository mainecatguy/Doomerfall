"""Converts each dungeon twice with --exact-shape and checks the two WADs are byte-identical.

Usage: python exact_determinism.py <DungeonConverter.dll> <out dir> [dungeon ...]
"""
import hashlib
import os
import re
import subprocess
import sys

DEFAULT = ["Privateer's Hold", "Scourg Barrow", "#1001", "#630439035", "#6634853", "#19021260", "#83032363"]
dll, out, names = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3:] or DEFAULT
bad = 0
for name in names:
    slug = re.sub(r"[^a-z0-9]", "", name.lower())
    sums = []
    for run in ("a", "b"):
        d = os.path.join(out, "det_" + run)
        os.makedirs(d, exist_ok=True)
        subprocess.run(["dotnet", dll, name, "--out", d, "--exact-shape"], capture_output=True, check=True)
        sums.append(hashlib.sha256(open(os.path.join(d, slug + ".wad"), "rb").read()).hexdigest())
    same = sums[0] == sums[1]
    bad += not same
    print(f"{name}: {'identical' if same else 'DIFFERENT'} sha256 {sums[0][:16]} {sums[1][:16]}")
sys.exit(1 if bad else 0)
