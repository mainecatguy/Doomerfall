"""Makes a cache file for engine_load.py from a converted map (work/notes/20261128-092351.md).

Usage: swap_mapwad.py BASE.ddt MAP.wad|- MAPNAME OUT.ddt [fresh]
BASE.ddt is the runtime conversion of the same location (its mesh and door lumps do not depend on the grid). MAP.wad is
a map step's WAD (profile_convert.py dungeon:<id>:cell8 or :quad); its map marker is renamed to MAPNAME, the runtime
name (engine_load.py map_name), and it replaces BASE's MAPWAD lump. "-" keeps BASE's own map. "fresh" appends a comment
to TEXTMAP. That changes the map's MD5, so UZDoom cannot reuse nodes it cached for that map and builds them again.
Format as in run_entries.py ddt_lumps.
"""
import struct
import sys
import zlib

NUL = b"\x00"


def name8(raw):
    return bytes(raw).rstrip(NUL)


def main():
    base, wad_path, mapname, out = sys.argv[1:5]
    fresh = len(sys.argv) > 5 and sys.argv[5] == "fresh"
    data = open(base, "rb").read()
    count, at, heads = struct.unpack("<i", data[4:8])[0], 8, []
    for _ in range(count):
        heads.append((data[at:at + 8], *struct.unpack("<II", data[at + 8:at + 16])))
        at += 16
    lumps = []
    for name, raw, packed in heads:
        lumps.append((name, zlib.decompress(data[at:at + packed]) if packed else b""))
        at += packed
    if wad_path == "-":
        wad = bytearray(next(body for nm, body in lumps if name8(nm) == b"MAPWAD"))
    else:
        wad = bytearray(open(wad_path, "rb").read())
    if fresh:
        n, dir_at = struct.unpack("<ii", wad[4:12])
        parts = []
        for i in range(n):
            e = dir_at + 16 * i
            off, size = struct.unpack("<ii", wad[e:e + 8])
            nm = bytes(wad[e + 8:e + 16])
            body = bytes(wad[off:off + size])
            if name8(nm) == b"TEXTMAP":
                body += b"\n// loadprofile fresh node build\n"
            parts.append((nm, body))
        new, table, pos = bytearray(wad[:4]) + NUL * 8, b"", 12
        for nm, body in parts:
            table += struct.pack("<ii", pos, len(body)) + nm
            new += body
            pos += len(body)
        new[4:12] = struct.pack("<ii", len(parts), pos)
        wad = new + table
    n, dir_at = struct.unpack("<ii", wad[4:12])
    for i in range(n):
        e = dir_at + 16 * i
        if name8(wad[e + 8:e + 16]).startswith((b"DDS", b"DDT")):
            wad[e + 8:e + 16] = mapname.encode().ljust(8, NUL)
    lumps = [(nm, bytes(wad) if name8(nm) == b"MAPWAD" else body) for nm, body in lumps]
    body, table = b"", b""
    for nm, raw in lumps:
        packed = zlib.compress(raw, 1) if raw else b""
        table += nm + struct.pack("<II", len(raw), len(packed))
        body += packed
    open(out, "wb").write(data[:4] + struct.pack("<i", len(lumps)) + table + body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
