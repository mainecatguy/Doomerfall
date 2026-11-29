"""Prints the loot parity report's tables from survey logs and rooms.py's counts.

usage: python report.py <rooms.json> <survey.log> [<survey.log> ...]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import analyze
import rooms

SHARE = 0.8  # card: about 80% of DRLAX's per-room and per-hallway rate
ARENA = "E2M8"  # boss arena: one huge floor, left out of per-room rates
ORDER = ["weapon", "modpack", "armor", "armor shard", "boots", "health", "ammo", "powerup", "backpack", "phase device",
         "skull", "map item", "supply crate", "gizmo", "DRLAX item"]
TIERS = ["common", "assembled", "exotic", "O-mod", "superior", "unique", "demonic", "legendary", "basic", "armor mod"]
SKIP = {"DRLAX prop"}


def loads_of(paths):
    """Yields (map, [(tag, cls, kind, x, y)]) for every complete load."""
    for path in paths:
        pending = []
        for line in Path(path).read_text(errors="replace").splitlines():
            f = line.split("|")
            if f[0] == "LSMAP":
                pending = []
            elif f[0] == "LS":
                pending.append((f[1], f[3], f[4], int(f[5]), int(f[6])))
            elif f[0] == "LSEND":
                yield f[1], pending


def labelled_maps():
    lumps = rooms.wad_lumps(rooms.DOOM)
    out = {}
    for n in range(1, 10):
        name = f"E2M{n}"
        verts_start = next(i for i, l in enumerate(lumps) if l[0] == name)
        raw = dict(lumps[verts_start + 1:verts_start + 11])["VERTEXES"]
        xs = [int.from_bytes(raw[i:i + 2], "little", signed=True) for i in range(0, len(raw), 4)]
        ys = [int.from_bytes(raw[i + 2:i + 4], "little", signed=True) for i in range(0, len(raw), 4)]
        nodes, labels = rooms.doom_nodes(lumps, name), []
        stats = rooms.segment(nodes, labels=labels)
        grid = {(i, j): labels[k] for k, (i, j, f) in enumerate(nodes)}
        out[name] = (min(xs), min(ys), grid, stats)
    return out


def place(entry, x, y):
    """The label of the nearest walk node to a position."""
    minx, miny, grid, _ = entry
    i, j = int((x - minx) // rooms.SPACING), int((y - miny) // rooms.SPACING)
    for r in range(0, 5):
        ring = [(abs(di) + abs(dj), grid[(i + di, j + dj)]) for di in range(-r, r + 1) for dj in range(-r, r + 1)
                if max(abs(di), abs(dj)) == r and (i + di, j + dj) in grid]
        if ring:
            return min(ring)[1]
    return "other"


def fmt(v):
    if v == 0:
        return "0"
    if v >= 10:
        return f"{v:.0f}"
    if v >= 1:
        return f"{v:.1f}"
    return f"{v:.2f}" if v >= 0.095 else f"{v:.3f}"


def one_in(v):
    return "-" if v <= 0 else (f"{fmt(v)} each" if v >= 1 else f"1 in {1 / v:.0f}")


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for row in rows:
        print("| " + " | ".join(row) + " |")
    print()


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    defs = analyze.definitions()
    maps = labelled_maps()
    loads = Counter()
    count = defaultdict(Counter)     # (kind, tier) -> (map, tag) -> n
    where = defaultdict(Counter)     # (kind, tier) -> (map, label) -> n
    present = defaultdict(Counter)   # (kind, tier) -> map -> loads holding at least one
    examples = defaultdict(Counter)
    for name, rows in loads_of(sys.argv[2:]):
        loads[name] += 1
        here = set()
        for tag, cls, kind, x, y in rows:
            what = analyze.classify(cls, kind, defs)
            if what is None or what[0] in SKIP:
                continue
            count[what][(name, tag)] += 1
            where[what][(name, place(maps[name], x, y))] += 1
            examples[what][cls] += 1
            here.add(what)
        for what in here:
            present[what][name] += 1
    names = sorted(loads)
    used = [m for m in names if m != ARENA]
    mean = lambda c, m, key: c[(m, key)] / loads[m]
    keys = sorted(count, key=lambda k: (ORDER.index(k[0]) if k[0] in ORDER else 99,
                                        TIERS.index(k[1]) if k[1] in TIERS else 99, k[1]))
    e2_rooms = sum(maps[m][3]["rooms"] for m in used)
    e2_halls = sum(maps[m][3]["halls"] for m in used)

    print(f"Loads per map: {dict(sorted(loads.items()))}\n")
    print("### Table 1: E2 loot per map\n")
    rows = []
    for k in keys:
        lying = sum(mean(count[k], m, "map") for m in names) / len(names)
        crate = sum(mean(count[k], m, "crate") for m in names) / len(names)
        chance = sum(present[k][m] / loads[m] for m in names) / len(names)
        top = ", ".join(c.replace("Dropped", "").replace("RL", "").replace("DRLAX_", "").replace("WorldSpawnPickup", "")
                        .replace("Pickup", "") for c, _ in examples[k].most_common(4))
        rows.append([k[0], k[1], fmt(lying), fmt(crate), fmt(lying + crate), f"{chance:.0%}", str(len(examples[k])), top])
    table(["kind", "tier", "lying on the map", "inside crates", "total per map", "maps with any", "different items", "most common"], rows)

    print("### Table 1b: per map\n")
    groups = ["weapon", "modpack", "armor", "boots", "health", "ammo", "powerup", "supply crate"]
    table(["map", "rooms", "hallways"] + groups, [
        [m, str(maps[m][3]["rooms"]), str(maps[m][3]["halls"])] +
        [fmt(sum(mean(count[k], m, t) for k in keys if k[0] == g for t in ("map", "crate"))) for g in groups] for m in names])

    print(f"### Table 2: per room and per major hallway (E2M1-M7 and M9: {e2_rooms} rooms, {e2_halls} hallways)\n")
    rates = {}
    rows = []
    for k in keys:
        buckets = {b: sum(mean(where[k], m, b) for m in used) for b in ("room", "hall", "other")}
        per_room = (buckets["room"] + buckets["other"]) / e2_rooms
        per_hall = buckets["hall"] / e2_halls
        total = sum(buckets.values())
        rates[k] = (per_room, per_hall)
        rows.append([k[0], k[1], fmt(per_room), one_in(per_room), fmt(per_hall), one_in(per_hall),
                     f"{buckets['room'] / total:.0%} / {buckets['hall'] / total:.0%} / {buckets['other'] / total:.0%}" if total else "-"])
    table(["kind", "tier", "per room", "", "per hallway", "", "lay in room / hallway / elsewhere"], rows)

    df = data["daggerfall"]
    sample = [v for n, v in df.items() if n.startswith("#")]

    def rooms_of(v):  # the converter's own room count, which knows where the doors are
        return v.get("converter_rooms", v["rooms"])

    for v in sample:
        v["size"] = rooms_of(v) + v["halls"]
    ranked = sorted(sample, key=lambda v: v["size"])
    typical = {k: median(v.get(k, 0) for v in sample) for k in ("halls", "pickups", "treasure", "enemies", "area")}
    typical["rooms"] = median(rooms_of(v) for v in sample)
    large = ranked[int(len(ranked) * 0.95)]
    large = {k: large.get(k, 0) for k in ("halls", "pickups", "treasure", "enemies", "area")} | {"rooms": rooms_of(large)}
    print("### Daggerfall dungeon sizes\n")
    ph = df.get("Privateer's Hold", {})
    print(f"{len(sample)} dungeons sampled. Rooms min/median/max {min(map(rooms_of, sample))}/{typical['rooms']:.0f}/{max(map(rooms_of, sample))}; "
          f"hallways {min(v['halls'] for v in sample)}/{typical['halls']:.0f}/{max(v['halls'] for v in sample)}.\n")
    e2_area = sum(maps[m][3]["area"] for m in used) / len(used)
    columns = [("E2 map (mean of 8)", {"rooms": e2_rooms / len(used), "halls": e2_halls / len(used), "area": e2_area})]
    columns += [("Privateer's Hold", {**ph, "rooms": rooms_of(ph)}), ("typical (median)", typical), ("very large (95th percentile)", large)]
    table(["", *[c[0] for c in columns]], [
        [label, *[fmt(c[1].get(key, 0) / scale) if c[1].get(key) is not None else "-" for c in columns]]
        for label, key, scale in (("rooms", "rooms", 1), ("major hallways", "halls", 1), ("walkable area (million sq units)", "area", 1e6),
                                  ("Doomerfall pickups today", "pickups", 1), ("treasure piles", "treasure", 1), ("encounter markers", "enemies", 1))])
    print(f"Converter check: on the sample its own room patches total {sum(v['converter_rooms'] for v in sample)}, "
          f"this script's copy of the rule {sum(v['rooms'] for v in sample)}.\n")

    print("### Today's pickups per room (sampled dungeons)\n")
    types = Counter()
    for v in sample:
        types.update(v.get("types", {}))
    total_rooms = sum(rooms_of(v) for v in sample)
    for name, n in types.most_common():
        print(f"- {name}: {n / total_rooms:.4f} per room ({n} in {total_rooms} rooms)")
    print()

    print("### Table 4: proposed (80% of DRLAX) and what a dungeon would hold\n")
    rows = []
    for k in keys:
        per_room, per_hall = (SHARE * r for r in rates[k])
        hold = [c["rooms"] * per_room + c["halls"] * per_hall for c in (typical, large)]
        by_area = SHARE * sum(mean(count[k], m, t) for m in used for t in ("map", "crate")) / len(used) / e2_area
        rows.append([k[0], k[1], fmt(per_room), fmt(per_hall), fmt(hold[0]), fmt(hold[1]),
                     fmt(by_area * typical["area"]), fmt(by_area * large["area"])])
    table(["kind", "tier", "per room", "per hallway", "typical dungeon", "very large", "typical, by floor area", "very large, by floor area"], rows)
    print("### Group totals\n")
    rows = []
    for g in ORDER:
        sel = [k for k in keys if k[0] == g]
        e2 = sum(mean(count[k], m, t) for k in sel for m in used for t in ("map", "crate")) / len(used)
        pr, ph_ = (SHARE * sum(rates[k][i] for k in sel) for i in (0, 1))
        rows.append([g, fmt(e2), fmt(pr), fmt(ph_), fmt(typical["rooms"] * pr + typical["halls"] * ph_),
                     fmt(large["rooms"] * pr + large["halls"] * ph_)])
    table(["kind", "E2 map", "proposed per room", "proposed per hallway", "typical dungeon", "very large"], rows)


if __name__ == "__main__":
    main()
