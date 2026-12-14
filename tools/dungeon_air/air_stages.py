"""Which converter stage gave a map difference its layout (test tool; after dungeon_air.py).

Usage: python air_stages.py <DungeonConverter.dll> <parity out dir> [dungeon slug ...]
For each "map: ..." sample in <out>/<slug>/air/samples.txt with a deciding point, converts the dungeon again with
DD_EXACT_DEBUG_AT (brief) at those points and reads the face the point is in: its final layout, the layout before the
sliver pass, the voted layout (majority of samples inside the face), and the model's own layout at the point (XSig).
  voted: face mixes layouts   the face's vote is not the model's layout at the point: the face covers ground of two
                              layouts and the point lies in the minority part (a dividing line was not kept).
  hollow pass                 the vote matched, the hollow-solid pass changed it.
  sliver pass                 the layout before the sliver pass matched, the sliver pass changed it.
  layout matches              the face's layout is the model's at the point: the difference comes later (sectors,
                              3D floors, map writing) or from Doom reading a plane where it does not hold.
Writes <out>/<slug>/air/stages.txt and prints the counts per class and stage.
"""
import collections
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dungeon_converter"))
from exact_parity import DEFAULT  # noqa: E402

LINE = re.compile(r"debug at ([-\d.]+),([-\d.]+): face (\d+) area (-?\d+) .* sig (\d+) (.*) \(before slivers (.*), voted (.*)\) zone \S+ \S+ model (.*)$")


def main():
    dll, out = sys.argv[1], os.path.abspath(sys.argv[2])
    names = {re.sub(r"[^a-z0-9]", "", n.lower()): n for n in DEFAULT}
    slugs = sys.argv[3:] or [s for s in names if os.path.exists(os.path.join(out, s, "air", "samples.txt"))]
    total = collections.Counter()
    for slug in slugs:
        work = os.path.join(out, slug, "air")
        rows = []
        for r in open(os.path.join(work, "samples.txt")):
            p = r.rstrip("\n").split("\t")
            m = re.match(r"at ([-\d.]+),([-\d.]+) ", p[5]) if len(p) > 5 and p[0].startswith("map:") else None
            if m: rows.append((p, f"{float(m.group(1)):.3f},{float(m.group(2)):.3f}"))
        if not rows: continue
        pts = os.path.join(work, "stage_points.txt")
        with open(pts, "w", newline="\n") as f: f.write("\n".join(sorted({q for _, q in rows})) + "\n")
        env = dict(os.environ, DD_EXACT_DEBUG_AT="@" + pts, DD_EXACT_DEBUG_BRIEF="1")
        res = subprocess.run(["dotnet", dll, names.get(slug, slug), "--out", os.path.join(work, "stage_conv"), "--exact-shape"],
                             capture_output=True, text=True, env=env)
        faces = {}
        for l in res.stdout.splitlines():
            m = LINE.search(l)
            if not m: continue
            key = f"{float(m.group(1)):.3f},{float(m.group(2)):.3f}"
            area = int(m.group(4))
            if area <= 0: continue
            if key not in faces or area < faces[key][0]:
                faces[key] = (area, int(m.group(3)), m.group(6).strip(), m.group(7).strip(), m.group(8).strip(), m.group(9).strip())
        c = collections.Counter()
        lines = []
        for p, q in rows:
            if q not in faces: stage = "no face found"; info = ""
            else:
                area, face, final, before, voted, model = faces[q]
                if voted != model: stage = "voted: face mixes layouts"
                elif before != voted: stage = "hollow pass"
                elif final != before: stage = "sliver pass"
                else: stage = "layout matches"
                info = f"face {face} area {area}: final {final} | before slivers {before} | voted {voted} | model {model}"
            c[(p[0], stage)] += 1
            lines.append("\t".join(p[:4]) + f"\t{stage}\t{p[5]}\t{info}")
        with open(os.path.join(work, "stages.txt"), "w") as f: f.write("\n".join(lines) + "\n")
        total.update(c)
        print(f"{slug}: " + ", ".join(f"{k[0]} / {k[1]} {v}" for k, v in sorted(c.items())), flush=True)
    print("all:")
    for k, v in sorted(total.items()): print(f"  {k[0]} / {k[1]}: {v}")


if __name__ == "__main__":
    main()
