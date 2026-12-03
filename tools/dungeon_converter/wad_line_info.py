"""Linedefs of a UDMF map by index (as UZDoom's Line.Index() reports them), with both sectors and their 3D floors.

usage: wad_line_info.py <map.wad> <index> [index ...]
"""
import re
import struct
import sys


def textmap(path):
    d = open(path, "rb").read()
    n, off = struct.unpack("<ii", d[4:12])
    for i in range(n):
        p, s, nm = struct.unpack("<ii8s", d[off + i * 16:off + i * 16 + 16])
        if nm.rstrip(b"\0") == b"TEXTMAP":
            return d[p:p + s].decode("latin-1")
    raise SystemExit("no TEXTMAP")


def main():
    t = textmap(sys.argv[1])
    kinds = {"vertex": [], "linedef": [], "sidedef": [], "sector": []}
    for k, b in re.findall(r"(vertex|linedef|sidedef|sector)\s*\{([^}]*)\}", t):
        kinds[k].append(dict((m.group(1), m.group(2).strip().strip('"')) for m in re.finditer(r"(\w+)\s*=\s*(\"[^\"]*\"|[^;]+);", b)))
    V, L, S, SE = kinds["vertex"], kinds["linedef"], kinds["sidedef"], kinds["sector"]
    slabs = {}  # tag -> control sectors (3D floors)
    for l in L:
        if l.get("special") == "160":
            slabs.setdefault(l.get("arg0"), []).append(SE[int(S[int(l["sidefront"])]["sector"])])

    def describe(sec):
        tags = [sec.get("id", "0")] + sec.get("moreids", "").split()
        txt = f"floor {sec.get('heightfloor')} ceil {sec.get('heightceiling')}" + (" sloped" if "floorplane_c" in sec or "ceilingplane_c" in sec else "")
        for tg in tags:
            for c in slabs.get(tg, []):
                txt += f" | slab {c.get('heightfloor')}..{c.get('heightceiling')}" + (" sloped" if "floorplane_c" in c or "ceilingplane_c" in c else "")
        return txt

    for a in sys.argv[2:]:
        l = L[int(a)]
        v1, v2 = V[int(l["v1"])], V[int(l["v2"])]
        print(f"line {a}: ({v1['x']},{v1['y']})-({v2['x']},{v2['y']}){' blocking' if 'blocking' in l else ''}")
        print("  front: " + describe(SE[int(S[int(l['sidefront'])]['sector'])]))
        if "sideback" in l:
            print("  back:  " + describe(SE[int(S[int(l['sideback'])]['sector'])]))


if __name__ == "__main__":
    main()
