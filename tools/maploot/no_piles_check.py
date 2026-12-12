"""Supply crate piles removed (owner, 2026-12-09): checks that converted dungeons hold no piles and keep their other loot.

usage: python no_piles_check.py <workdir> --old <DungeonConverter.exe before> --new <DungeonConverter.exe after> [COUNT]

Converts Privateer's Hold and COUNT other dungeons (default 30, spread over the main list) with both converters and
compares every map's things (TEXTMAP of each .wad written). Passes when, for every dungeon:
  - the old map had N piles ("loot placed: ... Cache=N") and the new one places none (no "Cache=" count) but reports
    the same N spots kept empty ("Removed_pile_spot=N");
  - the new map's things are exactly the old map's things (same text: type, item, position, flags) less some dungeon
    loot markers (type 31656), and a map with no piles loses nothing;
  - no two loot markers in the new map share a spot (closer than 8 units).
Prints one line a dungeon and a total. Converted maps stay in <workdir> (outside the repo: they are game data).
"""
import re
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
LOOT = 31656


def convert(exe, target, folder):
    folder.mkdir(parents=True, exist_ok=True)
    res = subprocess.run([exe, target, "--out", str(folder), "--arena2", ARENA2], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, errors="replace", timeout=300)
    placed = {}
    for line in res.stdout.splitlines():
        if line.startswith("loot placed: "):
            placed = {kv.split("=")[0]: int(kv.split("=")[1]) for kv in line.split(": ", 1)[1].split()}
    things = []
    for wad in sorted(folder.rglob("*.wad")):
        data = wad.read_bytes()
        if data[:4] not in (b"PWAD", b"IWAD"):
            continue
        n, off = struct.unpack_from("<ii", data, 4)
        for i in range(n):
            pos, size, name = struct.unpack_from("<ii8s", data, off + 16 * i)
            if name.rstrip(b"\0") == b"TEXTMAP":
                text = data[pos:pos + size].decode("latin-1")
                things += [(wad.name, m[0]) for m in re.finditer(r"thing \{[^}]*\}", text)]
    return placed, things, res.returncode


def field(thing, name):
    m = re.search(rf"\b{name} = (-?[\d.]+);", thing)
    return float(m[1]) if m else 0.0


def main():
    work = Path(sys.argv[1])
    args = sys.argv[2:]
    old, new = args[args.index("--old") + 1], args[args.index("--new") + 1]
    count = next((int(a) for a in args if a.isdigit()), 30)
    listing = subprocess.run([new, "--list-main", "--list-all", "--arena2", ARENA2], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, errors="replace").stdout
    ids = [m[1] for m in re.finditer(r"MAIN (\d+) .*hasDungeon=True", listing)]
    picked = ["Privateer's Hold"] + [f"#{i}" for i in ids[::max(1, len(ids) // count)][:count]]
    failures, piles_total, removed_total, kept_total = 0, 0, 0, 0
    for target in picked:
        name = re.sub(r"\W", "_", target)
        po, to, _ = convert(old, target, work / "old" / name)
        pn, tn, _ = convert(new, target, work / "new" / name)
        if not to:
            print(f"{target}: no map")
            continue
        problems = []
        piles = po.get("Cache", 0)
        if "Cache" in pn:
            problems.append(f"new map still places {pn['Cache']} piles")
        if pn.get("Removed_pile_spot", 0) != piles:
            problems.append(f"empty pile spots {pn.get('Removed_pile_spot', 0)} != old piles {piles}")
        co, cn = Counter(to), Counter(tn)
        added = cn - co
        removed = co - cn
        if added:
            problems.append(f"{sum(added.values())} things new or moved, e.g. {next(iter(added))[1][:120]}")
        bad = [t for t in removed.elements() if field(t[1], "type") != LOOT]
        if bad:
            problems.append(f"{len(bad)} non-loot things removed, e.g. {bad[0][1][:120]}")
        if not piles and removed:
            problems.append(f"{sum(removed.values())} things removed from a map that had no piles")
        spots = [(w, field(t, "x"), field(t, "y")) for w, t in tn if field(t, "type") == LOOT]
        seen = set()
        for w, x, y in spots:
            key = (w, round(x / 8), round(y / 8))
            if key in seen:
                problems.append(f"two loot markers share a spot at {x:.0f},{y:.0f}")
                break
            seen.add(key)
        loot_old = sum(1 for _, t in to if field(t, "type") == LOOT)
        loot_new = len(spots)
        piles_total += piles
        removed_total += sum(removed.values())
        kept_total += loot_new
        status = "FAIL " + "; ".join(problems) if problems else "ok"
        print(f"{target}: {len(to)} things -> {len(tn)}; piles {piles}, pile items removed {sum(removed.values())}, "
              f"loot markers {loot_old} -> {loot_new}: {status}", flush=True)
        failures += bool(problems)
    print(f"\n{len(picked)} dungeons, {piles_total} piles with {removed_total} items removed, {kept_total} loot markers "
          f"kept unchanged; failures {failures}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
