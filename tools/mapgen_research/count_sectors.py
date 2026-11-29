"""Count UDMF sectors, lines and 3D-floor control lines in converted WADs (raster vs span prototype).

Usage: python count_sectors.py <results dir>   (a run_cases.py output folder, e.g. ...\\mapgen-113243\\r2)
Prints one row per case: raster sectors/lines, span sectors/lines/3D-floor specials.
Used to compare against UZDoom's recursive MapLoader::FloodZone limit (loadprofile part 2, finding B).
"""
import re
import struct
import sys
from pathlib import Path


def textmap(wad):
    data = wad.read_bytes()
    _, n, off = struct.unpack_from("<4sii", data, 0)
    for i in range(n):
        pos, size, name = struct.unpack_from("<ii8s", data, off + 16 * i)
        if name.rstrip(b"\0") == b"TEXTMAP":
            return data[pos:pos + size].decode("latin-1")
    return ""


def counts(wad):
    t = textmap(wad)
    sectors = len(re.findall(r"^sector\b", t, re.M))
    lines = len(re.findall(r"^linedef\b", t, re.M))
    floors3d = len(re.findall(r"special\s*=\s*160\s*;", t))
    return sectors, lines, floors3d


def main():
    root = Path(sys.argv[1])
    print("case,raster_sectors,raster_lines,span_sectors,span_lines,span_3dfloor_lines")
    for case in sorted(p for p in root.iterdir() if p.is_dir()):
        raster = [w for w in case.glob("*.wad")]
        span = [w for w in (case / "span").glob("*.wad")] if (case / "span").is_dir() else []
        if not raster or not span:
            continue
        rs, rl, _ = counts(raster[0])
        ss, sl, sf = counts(span[0])
        print(f"{case.name},{rs},{rl},{ss},{sl},{sf}")


if __name__ == "__main__":
    main()
