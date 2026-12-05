"""Checks that every coven has a way in from Doom, from Daggerfall's own map data and the converter's town export.

usage: coven_doors.py --converter DungeonConverter.exe --groups ddruntime.groups.tsv --out DIR [--types T ...]

Daggerfall has two kinds of coven:
- the 14 locations of type Coven (witches' covens): MAPS.BSA gives them no dungeon (no MapDItem record) and their one
  WITC*.RMB block holds no buildings, so there is nothing to enter; the witches stand outside as faction flats;
- the locations whose dungeon type is Coven ("The Vyctolda Coven"): labyrinths, keeps and ruins with a real dungeon.
For every group (map) holding either kind, this converts the town (winter, as the paired tests do) and reads its
DDDOORS lump: a dungeon must have a dungeon door (kind 1) whose target is its own map id, and a Coven-type location
must have its witches (flats carrying an NPC id) in the exported flat list. --types also checks every location of the
listed location types for a dungeon door (for example DungeonKeep), which takes longer.
Writes report.tsv under --out and exits 1 if any location fails.
"""
import argparse
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "area_level"))
import dfdata  # noqa: E402

ARENA2 = Path(r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2")


def ddt_lumps(path):
    data = path.read_bytes()
    count, at, heads, lumps = struct.unpack("<i", data[4:8])[0], 8, [], {}
    for _ in range(count):
        heads.append((data[at:at + 8].rstrip(b"\0").decode(), *struct.unpack("<II", data[at + 8:at + 16])))
        at += 16
    for name, raw, packed in heads:
        lumps[name] = zlib.decompress(data[at:at + packed]) if packed else b""
        at += packed
    return lumps


def has_dungeon(records, locs):
    """Map id -> True if MAPS.BSA has a dungeon record (MapDItem) for that location, as MapsFile.ReadMapDItem."""
    out = {}
    by_region = {}
    for loc in locs:
        by_region.setdefault(loc["region"], []).append(loc)
    for region, rlocs in by_region.items():
        pitem, ditem = records[region * 4], records[region * 4 + 1]
        ids = set()
        if ditem:
            n = struct.unpack_from("<I", ditem, 0)[0]
            ids = {struct.unpack_from("<H", ditem, 4 + i * 8 + 6)[0] for i in range(n)}
        for i, loc in enumerate(rlocs):
            p = struct.unpack_from("<I", pitem, i * 4)[0] + len(rlocs) * 4
            doors = struct.unpack_from("<I", pitem, p)[0]
            p += 4 + doors * 6 + 33  # door elements, then the record header up to LocationId
            out[loc["map_id"]] = struct.unpack_from("<H", pitem, p)[0] in ids
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--converter", type=Path, required=True)
    ap.add_argument("--groups", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--types", nargs="*", default=[])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    locs = dfdata.read_locations(str(ARENA2))
    dungeon = has_dungeon(dfdata._bsa_records(str(ARENA2 / "MAPS.BSA")), locs)
    by_key = {f"{l['region_name']}/{l['name']}": l for l in locs}
    wanted = []  # (group, location)
    for line in args.groups.read_text(errors="replace").splitlines():
        cols = line.split("\t")
        if len(cols) < 4 or not cols[0].isdigit():
            continue
        for part in cols[3].split("; "):
            m = re.match(r"(.+) (\w+) \d+x\d+$", part)
            loc = m and by_key.get(m[1])
            if loc and (loc["ltype_name"] == "Coven" or loc["dtype_name"] == "Coven" or loc["ltype_name"] in args.types):
                wanted.append((int(cols[0]), loc))
    found = {l["map_id"] for _, l in wanted}
    missing = [l for l in locs if (l["ltype_name"] == "Coven" or l["dtype_name"] == "Coven") and l["map_id"] not in found]

    rows, bad = [], 0
    towns = {}
    for group, loc in wanted:
        if group not in towns:
            ddt = args.out / f"T{group:05d}W.ddt"
            if not ddt.exists():
                r = subprocess.run([str(args.converter), "--group", str(group), "--ddt", str(ddt), "--out", str(args.out / "work" / str(group)),
                                    "--arena2", str(ARENA2), "--winter"], capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
                if r.returncode != 0 or not ddt.exists():
                    towns[group] = None
                    print(f"group {group}: conversion failed: {(r.stdout + r.stderr)[-300:]}")
            if group not in towns:
                lumps = ddt_lumps(ddt)
                doors = [d.split() for d in lumps.get("DDDOORS", b"").decode().splitlines() if d.strip()]
                flats = lumps.get("DFFLATS", b"").decode(errors="replace").splitlines()
                towns[group] = (doors, flats)
        town = towns[group]
        kind = "coven site" if loc["ltype_name"] == "Coven" else f"{loc['dtype_name'] or 'no'} dungeon"
        if town is None:
            ok, detail = False, "conversion failed"
        elif dungeon[loc["map_id"]]:
            n = sum(1 for d in town[0] if d[0] == "1" and d[1] == str(loc["map_id"]))
            ok, detail = n > 0, f"dungeon doors to it: {n}"
        else:
            # Only a Coven-type site may lack a dungeon; it passes when its witches reached the map as NPCs.
            npcs = sum(1 for f in town[1] if re.search(r"\s[0-9a-f]{16}$", f))
            ok = loc["ltype_name"] == "Coven" and npcs > 0
            detail = f"no dungeon in Daggerfall (nothing to enter); NPC flats in the map: {npcs}"
        bad += not ok
        rows.append(f"{'PASS' if ok else 'FAIL'}\t{group}\t{loc['map_id']}\t{loc['region_name']}/{loc['name']}\t{loc['ltype_name']}\t{kind}\t{detail}")
    for loc in missing:
        bad += 1
        rows.append(f"FAIL\t-\t{loc['map_id']}\t{loc['region_name']}/{loc['name']}\t{loc['ltype_name']}\tnot in any group\t")
    (args.out / "report.tsv").write_text("result\tgroup\tmap id\tlocation\ttype\tkind\tdetail\n" + "\n".join(rows) + "\n")
    print("\n".join(r for r in rows if not r.startswith("PASS")) or "all pass")
    print(f"{len(rows)} locations, {bad} failing, {len(towns)} maps converted; report: {args.out / 'report.tsv'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
