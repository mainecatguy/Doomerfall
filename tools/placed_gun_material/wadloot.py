"""Lists the DoomerfallLoot markers (thing type 31656) in a converted map WAD, or in a town cache's .ddt maps.

usage: python wadloot.py <map.wad>
Prints each map's loot markers: arg0 (the DoomerfallLootTable index), x, y and the thing's index in map order.
"""
import re
import struct
import sys


def maps(path):
    data = open(path, "rb").read()
    count, off = struct.unpack_from("<ii", data, 4)
    current = None
    for k in range(count):
        pos, size = struct.unpack_from("<ii", data, off + 16 * k)
        name = data[off + 16 * k + 8:off + 16 * k + 16].rstrip(b"\0").decode()
        if size == 0:
            current = name
        elif name == "TEXTMAP":
            yield current, data[pos:pos + size].decode(errors="replace")


def loot(textmap):
    things = re.findall(r"thing\s*\{([^}]*)\}", textmap)
    for index, body in enumerate(things):
        if re.search(r"\btype\s*=\s*31656\s*;", body):
            arg = re.search(r"\barg0\s*=\s*(\d+)", body)
            x, y = (float(re.search(rf"\b{c}\s*=\s*([-\d.]+)", body).group(1)) for c in "xy")
            yield index, int(arg.group(1)) if arg else 0, x, y


if __name__ == "__main__":
    for name, text in maps(sys.argv[1]):
        found = list(loot(text))
        print(name, len(found), "loot markers")
        for index, arg, x, y in found:
            print(f"  thing {index} arg0 {arg} at {x:.0f},{y:.0f}")
