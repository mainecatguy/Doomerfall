"""Lists the one-level-wall lines (3D midtex) of a converted map near a point, with the band each blocks (test tool).

Usage: python midtex_lines.py <map.wad> x y [radius]
Band = the engine's P_GetMidTexturePosition for a bottom-pegged STONE2 (128 tall): bottom = offsety_mid / scaley_mid
+ the higher sector heightfloor, top = bottom + ceil(128 / scaley_mid).
"""
import math
import re
import sys

from parity_causes import textmap


def blocks(text, kind):
    return [dict(re.findall(r"(\w+)\s*=\s*\"?([^;\"]*)\"?;", m.group(1))) for m in re.finditer(kind + r"\s*\{([^}]*)\}", text)]


def main():
    wad, x, y = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    r = float(sys.argv[4]) if len(sys.argv) > 4 else 48
    text = textmap(wad)
    verts, lines, sides, sectors = (blocks(text, k) for k in ("vertex", "linedef", "sidedef", "sector"))
    for i, l in enumerate(lines):
        if l.get("midtex3d") != "true": continue
        a, b = verts[int(l["v1"])], verts[int(l["v2"])]
        ax, ay, bx, by = float(a["x"]), float(a["y"]), float(b["x"]), float(b["y"])
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        if math.hypot(ax + t * dx - x, ay + t * dy - y) > r: continue
        f, k = sides[int(l["sidefront"])], sides[int(l["sideback"])]
        peg = max(float(sectors[int(f["sector"])]["heightfloor"]), float(sectors[int(k["sector"])]["heightfloor"]))
        scale = float(f["scaley_mid"])
        bottom = float(f["offsety_mid"]) / scale + peg
        print(f"line {i} ({ax:.1f},{ay:.1f})-({bx:.1f},{by:.1f}) band {bottom:.1f}..{bottom + math.ceil(128 / scale - 1e-6):.1f}")


main()
