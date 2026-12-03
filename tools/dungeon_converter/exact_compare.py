"""Today's grid converter against --exact-shape on a set of dungeons: counts, time, and accuracy against the models.

Usage: python exact_compare.py <DungeonConverter.dll> <out dir> [dungeon ...]
Writes <out>/<grid|exact>/<slug>.wad and prints one block per dungeon. See work/notes/20261202-225844.md.
"""
import os
import re
import subprocess
import sys
import time

DEFAULT = ["Privateer's Hold", "Scourg Barrow", "#1001", "#630439035", "#6634853", "#19021260", "#83032363"]
KEEP = re.compile(r"^(sectors|boundary|real wall|exact shape|candidates|split|faces|map|exact time|heights|floor height|"
                  r"ceiling height|map line|wall-like|biggest)")


def run(cmd, env=None):
    start = time.perf_counter()
    out = subprocess.run(cmd, capture_output=True, text=True, env=env)
    return time.perf_counter() - start, out


def main():
    dll, out = sys.argv[1], os.path.abspath(sys.argv[2])
    names = sys.argv[3:] or DEFAULT
    for kind in ("grid", "exact"):
        os.makedirs(os.path.join(out, kind), exist_ok=True)
    for name in names:
        slug = re.sub(r"[^a-z0-9]", "", name.lower())
        print(f"== {name} ({slug})")
        prof = os.path.join(out, "grid", slug + ".profile.txt")
        if os.path.exists(prof):
            os.remove(prof)
        took, res = run(["dotnet", dll, name, "--out", os.path.join(out, "grid")], dict(os.environ, DD_PROFILE=prof))
        print(f"  grid: exit {res.returncode}, wall {took:.2f} s")
        for line in res.stdout.splitlines():
            if KEEP.match(line):
                print("    " + line)
        if os.path.exists(prof):
            stages = [ln.split() for ln in open(prof)]
            geo = sum(float(s[2]) for s in stages if s[1] in ("build-grid", "walls-posts", "stairs-gaps-ceilings-lids", "doors",
                                                              "assign-planes", "water-slivers", "write-map"))
            load = sum(float(s[2]) for s in stages if s[1] == "load-geometry")
            print(f"    grid stages ms: load {load:.0f}, collision geometry (build-grid..write-map, no route/start) {geo:.0f}")
        took, res = run(["dotnet", dll, name, "--out", os.path.join(out, "exact"), "--exact-shape"])
        print(f"  exact: exit {res.returncode}, wall {took:.2f} s")
        for line in res.stdout.splitlines():
            if KEEP.match(line):
                print("    " + line)
        for kind in ("grid", "exact"):
            wad = os.path.join(out, kind, slug + ".wad")
            _, res = run(["dotnet", dll, name, "--out", os.path.join(out, "measure"), "--exact-measure", wad])
            print(f"  measure {kind}:")
            for line in res.stdout.splitlines():
                print("    " + line)
            if res.returncode:
                print("    " + res.stderr[-400:])
        sys.stdout.flush()


if __name__ == "__main__":
    main()
