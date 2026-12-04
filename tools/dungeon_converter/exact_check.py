"""Exact-shape regression check: convert each dungeon with --exact-shape and score it against the models.

Usage: python exact_check.py <DungeonConverter.dll> <out dir> [dungeon ...]
Prints the converter summary and the full --exact-measure report (including listed missing walls) per dungeon.
See work/notes/20261203-135151.md.
"""
import os
import re
import subprocess
import sys

DEFAULT = ["Privateer's Hold", "Scourg Barrow", "#1001", "#630439035", "#6634853", "#19021260", "#83032363"]


def main():
    dll, out = sys.argv[1], os.path.abspath(sys.argv[2])
    extra = [a for a in sys.argv[3:] if a.startswith("--")]
    names = [a for a in sys.argv[3:] if not a.startswith("--")] or DEFAULT
    os.makedirs(out, exist_ok=True)
    bad = 0
    for name in names:
        slug = re.sub(r"[^a-z0-9]", "", name.lower())
        print(f"== {name} ({slug})", flush=True)
        res = subprocess.run(["dotnet", dll, name, "--out", out, "--exact-shape"], capture_output=True, text=True)
        for line in res.stdout.splitlines()[-4:]:
            print("  " + line)
        if res.returncode != 0:
            print(f"  convert failed, exit {res.returncode}\n{res.stderr[-2000:]}")
            bad += 1
            continue
        res = subprocess.run(["dotnet", dll, name, "--out", out, "--exact-measure", os.path.join(out, slug + ".wad")] + extra,
                             capture_output=True, text=True)
        for line in res.stdout.splitlines():
            if not line.startswith(("Loading", "Location")):
                print("  " + line)
        if res.returncode != 0:
            print(f"  measure failed, exit {res.returncode}\n{res.stderr[-2000:]}")
            bad += 1
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
