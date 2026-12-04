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
        took, res = run(["dotnet", dll, name, "--out", os.path.join(out, "grid"), "--grid-shape"], dict(os.environ, DD_PROFILE=prof))
        print(f"  grid: exit {res.returncode}, wall {took:.2f} s")
        for line in res.stdout.splitlines():
            if KEEP.match(line):
                print("    " + line)
        if os.path.exists(prof):
            stages = [(ln.split()[1], float(ln.split()[2])) for ln in open(prof)]
            st = dict(stages)
            print("    grid stages ms: " + ", ".join(f"{n} {v:.0f}" for n, v in stages))
            # Work the exact path also does (or has a counterpart for): read the faces, walls, gap mending, planes,
            # slivers, sectors, boundary lines, slab and other control text, the WAD write. With the finer marks,
            # "stairs-gaps-ceilings-lids" times only the lid rims and "water-slivers" only the slivers.
            like = ["build-grid", "walls-posts", "gaps", "assign-planes", "water-slivers", "write-map-sectors",
                    "write-map-boundaries", "write-map-controls-text", "write-map"]
            omitted = ["stairs", "ceilings", "stairs-gaps-ceilings-lids", "doors", "water", "write-map-measure-fit",
                       "write-map-markers-pickups", "route-nodes", "find-start-points"]
            print("    grid like-for-like collision ms: %.0f (%s); omitted by exact ms: %.0f (%s); load %.0f" % (
                sum(st.get(n, 0) for n in like), " + ".join("%s %.0f" % (n, st.get(n, 0)) for n in like),
                sum(st.get(n, 0) for n in omitted), ", ".join("%s %.0f" % (n, st.get(n, 0)) for n in omitted),
                st.get("load-geometry", 0)))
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
