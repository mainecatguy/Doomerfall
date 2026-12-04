"""Like-for-like conversion time, grid against --exact-shape, median of N runs (default 3).

Usage: python exact_timing.py <DungeonConverter.dll> <out dir> [--runs 3] [dungeon ...]
Grid "like-for-like" sums only the DD_PROFILE stages the exact path also does or has a counterpart for (see LIKE);
"omitted" sums grid stages the exact path leaves out. See work/notes/20261202-225844.md.
"""
import os
import re
import statistics
import subprocess
import sys

LIKE = ["build-grid", "walls-posts", "gaps", "assign-planes", "water-slivers", "write-map-sectors",
        "write-map-boundaries", "write-map-controls-text", "write-map"]
GAMEPLAY = ["stairs", "ceilings", "stairs-gaps-ceilings-lids"]  # stair relaxing, ceiling relief, lid rims
OTHER = ["doors", "water", "write-map-markers-pickups", "route-nodes", "find-start-points"]
MEASURE = ["write-map-measure-fit"]
DEFAULT = ["Privateer's Hold", "Scourg Barrow", "#1001", "#630439035", "#6634853", "#19021260", "#83032363"]


def main():
    args = sys.argv[1:]
    runs = 3
    if "--runs" in args:
        i = args.index("--runs"); runs = int(args[i + 1]); del args[i:i + 2]
    dll, out, names = args[0], os.path.abspath(args[1]), args[2:] or DEFAULT
    for name in names:
        slug = re.sub(r"[^a-z0-9]", "", name.lower())
        rows = {"like": [], "gameplay": [], "other": [], "measure": [], "exact": [], "load": []}
        stage_runs = []
        for _ in range(runs):
            prof = os.path.join(out, "grid", slug + ".timing.txt")
            if os.path.exists(prof):
                os.remove(prof)
            subprocess.run(["dotnet", dll, name, "--out", os.path.join(out, "grid"), "--grid-shape"], capture_output=True,
                           env=dict(os.environ, DD_PROFILE=prof))
            st = {}
            for ln in open(prof):
                p = ln.split(); st[p[1]] = float(p[2])
            stage_runs.append(st)
            for key, names_ in (("like", LIKE), ("gameplay", GAMEPLAY), ("other", OTHER), ("measure", MEASURE)):
                rows[key].append(sum(st.get(n, 0) for n in names_))
            rows["load"].append(st.get("load-geometry", 0))
            res = subprocess.run(["dotnet", dll, name, "--out", os.path.join(out, "exact"), "--exact-shape"], capture_output=True, text=True)
            rows["exact"].append(float(re.search(r"total (\d+)", res.stdout).group(1)))
        med = {k: statistics.median(v) for k, v in rows.items()}
        per = {n: statistics.median(s.get(n, 0) for s in stage_runs) for n in LIKE + GAMEPLAY + OTHER + MEASURE}
        print(f"== {name}: median of {runs} ms: grid like-for-like {med['like']:.0f}, exact {med['exact']:.0f} "
              f"(ratio {med['like'] / med['exact']:.1f}x); grid omitted by exact: gameplay passes {med['gameplay']:.0f}, "
              f"doors/water/markers/pickups/route/start {med['other']:.0f}, wall-fit measuring {med['measure']:.0f}; load {med['load']:.0f}; "
              f"exact runs {', '.join('%.0f' % v for v in rows['exact'])}")
        print("   grid stage medians: " + ", ".join(f"{n} {v:.0f}" for n, v in per.items()))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
