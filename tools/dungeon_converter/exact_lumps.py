"""Counts the gameplay content of a converted dungeon WAD, to compare an exact-shape map with the grid map.

Usage: python exact_lumps.py <map.wad> [<other.wad> ...]
Prints things by type group, door sight blockers (3D floor type 19), water volumes (type 2), and the DFPOINTS lines.
"""
import re
import struct
import sys


def lumps(path):
    data = open(path, "rb").read()
    count, table = struct.unpack("<ii", data[4:12])
    for k in range(count):
        offset, length = struct.unpack("<ii", data[table + 16 * k:table + 16 * k + 8])
        yield data[table + 16 * k + 8:table + 16 * k + 16].rstrip(b"\0").decode(), data[offset:offset + length].decode("ascii", "replace")


def main():
    for path in sys.argv[1:]:
        out = {}
        for name, body in lumps(path):
            if name == "TEXTMAP":
                out["things"] = body.count("thing {")
                out["doorBlockers"] = len(re.findall(r"special = 160; arg0 = \d+; arg1 = 19;", body))
                out["waterVolumes"] = len(re.findall(r"special = 160; arg0 = \d+; arg1 = 2;", body))
                out["sectors"] = body.count("sector {")
            elif name == "DFPOINTS":
                lines = body.splitlines()
                out["start"] = lines[0] if lines else ""
                for tag in ("N", "E", "D", "DC"):
                    out[tag] = sum(1 for x in lines if x.split(" ", 1)[0] == tag)
        print(path, " ".join(f"{k}={v}" for k, v in out.items()))


if __name__ == "__main__":
    main()
