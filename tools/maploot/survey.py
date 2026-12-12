"""maploot 02 survey: converts many dungeons and compares their loot per room and hallway unit with 66% of DRLA X.

usage: python survey.py <workdir> [COUNT] [--old <old DungeonConverter.exe>] [--repeat N]

Builds nothing: pass converters built from tools/dungeon_converter (see the notes). For each dungeon it reads the
converter's "pickups:", "loot:", "loot placed:" and "loot expected:" lines. Writes <workdir>/survey.json and prints:
  - per kind: target (goal card, per room / per hallway x the units counted), expected (the converter's own odds, sum
    over every unit), placed (what was actually placed), as ratios to the target
  - health and ammo spot items against the old converter (today), if --old is given
  - each dungeon's lean; and whether the first N dungeons convert to identical maps twice (--repeat, default 3)
Converted maps stay in <workdir> (outside the repo: they are game data).
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

NEW = r"D:\dev\DoomDaggerfall-build\maploot2\converter\DungeonConverter.exe"
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
# Goal card (maploot 02): part 1's section 2 at 66%, per room / per hallway. The gun and pack totals included the
# supply crate piles' contents; the owner removed the piles (2026-12-09) and kept the loose rates, so guns, packs and
# DRLA X items now come out below these targets by what the piles gave (LootExport.cs LooseRate).
TARGETS = {
    "GunCommon": (0.099, 0.066), "GunExotic": (0.026, 0.017),
    "GunSuperior+GunAssembled": (0.0026, 0.0013),
    "GunUnique": (0.0006, 0.0002), "GunDemonic+GunLegendary": (0.0006 / 11, 0.0002 / 11),
    "ModBasic": (0.0145, 0.011), "ModExotic": (0.0022, 0.0017),
    "Powerup": (0.064, 0.018), "Backpack": (0.013, 0.018),
    "Skull": (0.66 * 0.029 / 48, 0.66 * 0.029 / 48 * 2 / 3), "DrlaxItem": (0.66 * 0.23 / 48, 0.66 * 0.23 / 48 * 2 / 3),
    "Gizmo (spots: 5/6 of 0.0066)": (0.0066 * 5 / 6, 0.0),
}
POWERUPS = {"berserk", "invisibility", "visor", "soulsphere", "megasphere", "invulnerability"}
GIZMOS = {"fabricator", "reviser", "extractor", "tome", "shrine"}


def convert(exe, target, folder):
    folder.mkdir(parents=True, exist_ok=True)
    res = subprocess.run([exe, target, "--out", str(folder), "--arena2", ARENA2], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, errors="replace", timeout=300)
    out = {"types": {}, "placed": {}, "expected": {}}
    for line in res.stdout.splitlines():
        m = re.search(r"types (.*?), lean", line)
        if line.startswith("pickups:") and m:
            out["types"] = {t.rsplit("x", 1)[0]: int(t.rsplit("x", 1)[1]) for t in m[1].split()}
            a = re.search(r"armory swaps (\d+)", line)
            out["armory_swaps"] = int(a[1]) if a else 0
        m = re.match(r"loot: (\d+) room units, (\d+) hallway units in (\d+) hallways; lean (.*)", line)
        if m:
            out["rooms"], out["halls"], out["hall_patches"], out["lean"] = int(m[1]), int(m[2]), int(m[3]), m[4]
        for key in ("placed", "expected"):
            if line.startswith(f"loot {key}: "):
                out[key] = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in line.split(": ", 1)[1].split()}
    if not out["types"]:
        return None
    return out


def digest(folder):
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def main():
    work = Path(sys.argv[1])
    args = sys.argv[2:]
    count = int(args[0]) if args and args[0].isdigit() else 60
    old = args[args.index("--old") + 1] if "--old" in args else None
    repeat = int(args[args.index("--repeat") + 1]) if "--repeat" in args else 3
    listing = subprocess.run([NEW, "--list-main", "--list-all", "--arena2", ARENA2], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, errors="replace").stdout
    ids = [m[1] for m in re.finditer(r"MAIN (\d+) .*hasDungeon=True", listing)]
    picked = ["Privateer's Hold"] + [f"#{i}" for i in ids[::max(1, len(ids) // count)][:count]]
    result = {}
    for n, target in enumerate(picked):
        name = re.sub(r"\W", "_", target)
        out = convert(NEW, target, work / "new" / name)
        if not out or "rooms" not in out:
            print(target, "no map", flush=True)
            continue
        if old:
            o = convert(old, target, work / "old" / name)
            out["old_types"] = o["types"] if o else {}
        if n < repeat:
            first = digest(work / "new" / name)
            convert(NEW, target, work / "again" / name)
            out["same_twice"] = first == digest(work / "again" / name)
        result[target] = out
        print(target, out["rooms"], out["halls"], out["lean"], "armory swaps", out.get("armory_swaps"), flush=True)
        (work / "survey.json").write_text(json.dumps(result, indent=1))

    R = sum(d["rooms"] for d in result.values())
    H = sum(d["halls"] for d in result.values())
    print(f"\n{len(result)} dungeons, {R} room units, {H} hallway units")
    unplaced = sum(int(m[1]) for d in result.values() for m in [re.search(r"unplaced groups (\d+)", d["lean"])] if m)
    print(f"unplaced loot groups: {unplaced}; armories: {sum('armory yes' in d['lean'] for d in result.values())}, "
          f"their swaps: {sum(d.get('armory_swaps', 0) for d in result.values())}")

    def total(d, key, name):
        src = d[key]
        if name == "Powerup":
            v = src.get("Powerup_(added)", 0)
            if key == "placed":
                v += sum(c for t, c in d["types"].items() if t in POWERUPS)
            else:
                v += 0.021 * d["rooms"]  # today's spot share, as the converter assumes
            return v
        if name.startswith("Gizmo"):
            return src.get("Gizmo", 0)
        return sum(src.get(part, 0) for part in name.split("+"))

    print(f"{'kind':34} {'target':>9} {'expected':>9} {'exp/tgt':>8} {'placed':>7} {'pl/tgt':>7}")
    for name, (room, hall) in TARGETS.items():
        target = room * R + hall * H
        exp = sum(total(d, "expected", name) for d in result.values())
        # The converter's expectations leave out armory swaps; they are in the placed counts.
        placed = sum(total(d, "placed", name) for d in result.values())
        print(f"{name:34} {target:9.2f} {exp:9.2f} {exp / target if target else 0:8.2f} {placed:7.0f} {placed / target if target else 0:7.2f}")
    if old:
        print("\nhealth and ammo spot items, new / today:")
        for kind in ("health", "clips", "shells", "rockets", "cells"):
            a = sum(d["types"].get(kind, 0) for d in result.values())
            b = sum(d["old_types"].get(kind, 0) for d in result.values())
            print(f"  {kind:8} {a:6} / {b:6} = {a / b if b else 0:.3f}")
        a = sum(sum(c for t, c in d["types"].items() if t in POWERUPS) for d in result.values())
        b = sum(sum(c for t, c in d["old_types"].items() if t in POWERUPS) for d in result.values())
        g = sum(sum(c for t, c in d["old_types"].items() if t in GIZMOS) for d in result.values())
        print(f"  spot powerups {a} / {b}; today's spot gizmos {g} ({g / max(1, R):.4f} per room unit)")
    same = [d["same_twice"] for d in result.values() if "same_twice" in d]
    print(f"\nsame map twice: {sum(same)} of {len(same)}")


if __name__ == "__main__":
    main()
