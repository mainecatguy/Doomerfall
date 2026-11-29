"""Counts rooms and major hallways the same way on Doom E2 maps and converted Daggerfall dungeons.

usage: python rooms.py <workdir> [COUNT]        (COUNT dungeons spread over the map table; default 60)
Needs the converter built by tools/pickups/mix_survey.py and DOOM.WAD. Writes <workdir>/rooms.json.

Both kinds of map become the same walk grid: nodes 24 Doom units apart, joined to a neighbor when the floor differs by
at most a 24 unit step, closed doors splitting them. Daggerfall's grid is the converter's own (DD_PICKUP_DUMP); Doom's
is rasterized here from the WAD.
  room          the dungeon pickup rule (PickupExport.cs): a connected patch at least 3 steps (72 units) from every edge,
                of 6 nodes or more; a patch counts as max(1, round(nodes / 90)) rooms.
  major hallway floor more than 3 steps from every room patch, connected, whose longest walk is 768 units or more;
                it counts as max(1, round(length / 1024)) hallways.
"""
import json
import math
import os
import re
import struct
import subprocess
import sys
from collections import deque
from pathlib import Path

CONVERTER = r"D:\dev\DoomDaggerfall-build\pickupmix\converter\DungeonConverter.exe"
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
DOOM = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
SPACING, STEP, RADIUS, HEADROOM = 24, 24, 12, 56
CORE, MIN_ROOM, ROOM_NODES, HALL_MIN, HALL_UNIT = 3, 6, 90, 768, 1024
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def segment(nodes, depth=None, labels=None):
    """nodes: list of (i, j, floor) in units of SPACING. depth: steps from an edge, if already known (the converter's,
    which also counts doors as edges; Doom doors are already gaps in the grid). Returns room and hallway counts."""
    at = {}
    for k, (i, j, f) in enumerate(nodes):
        at.setdefault((i, j), []).append(k)
    near = []
    for k, (i, j, f) in enumerate(nodes):
        near.append([m for di, dj in DIRS for m in at.get((i + di, j + dj), ())
                     if abs(nodes[m][2] - f) <= STEP])

    def flood(starts, dist, allow):
        queue = deque(starts)
        while queue:
            k = queue.popleft()
            for m in near[k]:
                if dist[m] > dist[k] + 1 and allow(m):
                    dist[m] = dist[k] + 1
                    queue.append(m)
        return dist

    big = 10 ** 9
    if depth is None:
        edge = [k for k in range(len(nodes)) if len(near[k]) < 4]
        depth = flood(edge, [0 if len(near[k]) < 4 else big for k in range(len(nodes))], lambda m: True)

    def parts(member):
        done = set()
        for k in range(len(nodes)):
            if k in done or not member(k):
                continue
            done.add(k)
            out, queue = [], deque([k])
            while queue:
                a = queue.popleft()
                out.append(a)
                for m in near[a]:
                    if m not in done and member(m):
                        done.add(m)
                        queue.append(m)
            yield out

    patches = [p for p in parts(lambda k: depth[k] >= CORE) if len(p) >= MIN_ROOM]
    rooms = sum(max(1, round(len(p) / ROOM_NODES)) for p in patches)
    core = [k for p in patches for k in p]
    from_room = [big] * len(nodes)
    for k in core:
        from_room[k] = 0
    flood(core, from_room, lambda m: True)

    halls, hall_patches, hall_length = 0, 0, 0
    if labels is not None:  # each node: "room" (patch or its rim), "hall" (major hallway) or "other"
        labels[:] = ["room" if from_room[k] <= CORE else "other" for k in range(len(nodes))]
    for p in parts(lambda k: from_room[k] > CORE):
        members = set(p)
        start = p[0]
        for _ in range(2):  # double sweep: the longest walk inside the patch
            dist = {start: 0}
            queue = deque([start])
            while queue:
                a = queue.popleft()
                for m in near[a]:
                    if m in members and m not in dist:
                        dist[m] = dist[a] + 1
                        queue.append(m)
            start = max(dist, key=dist.get)
        length = max(dist.values()) * SPACING
        if length >= HALL_MIN:
            hall_patches += 1
            if labels is not None:
                for k in p:
                    labels[k] = "hall"
            hall_length += length
            halls += max(1, round(length / HALL_UNIT))
    return {"nodes": len(nodes), "area": len(nodes) * SPACING * SPACING, "room_patches": len(patches), "rooms": rooms,
            "hall_patches": hall_patches, "halls": halls, "hall_length": hall_length}


def wad_lumps(path):
    data = Path(path).read_bytes()
    count, offset = struct.unpack_from("<ii", data, 4)
    out = []
    for n in range(count):
        at, size = struct.unpack_from("<ii", data, offset + 16 * n)
        name = data[offset + 16 * n + 8:offset + 16 * n + 16].rstrip(b"\0").decode()
        out.append((name, data[at:at + size]))
    return out


def doom_nodes(lumps, name):
    start = next(i for i, l in enumerate(lumps) if l[0] == name)
    d = dict(lumps[start + 1:start + 11])
    verts = list(struct.iter_unpack("<hh", d["VERTEXES"]))
    sides = list(struct.iter_unpack("<hh8s8s8sh", d["SIDEDEFS"]))
    sectors = list(struct.iter_unpack("<hh8s8shhh", d["SECTORS"]))
    lines = list(struct.iter_unpack("<HHHHHHH", d["LINEDEFS"]))
    edges = [[] for _ in sectors]
    walls = []
    for v1, v2, flags, special, tag, front, back in lines:
        a, b = verts[v1], verts[v2]
        f = sides[front][5] if front != 0xFFFF else None
        k = sides[back][5] if back != 0xFFFF else None
        if f != k:
            for s in (f, k):
                if s is not None:
                    edges[s].append((a, b))
        blocking = f is None or k is None or flags & 1
        if not blocking:
            (lf, lc), (rf, rc) = sectors[f][:2], sectors[k][:2]
            blocking = abs(lf - rf) > STEP or min(lc, rc) - max(lf, rf) < HEADROOM
        if blocking:
            walls.append((a, b))
    minx, miny = min(v[0] for v in verts), min(v[1] for v in verts)
    floor = {}
    for s, es in enumerate(edges):
        if not es or sectors[s][1] - sectors[s][0] < HEADROOM:
            continue
        ys = [p[1] for e in es for p in e]
        for j in range(int((min(ys) - miny) // SPACING), int((max(ys) - miny) // SPACING) + 1):
            y = miny + (j + 0.5) * SPACING
            xs = sorted(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in es if (a[1] > y) != (b[1] > y))
            for left, right in zip(xs[::2], xs[1::2]):
                for i in range(math.ceil((left - minx) / SPACING - 0.5), int((right - minx) / SPACING - 0.5) + 1):
                    floor[(i, j)] = sectors[s][0]
    for (ax, ay), (bx, by) in walls:  # a body does not fit closer than RADIUS to a blocking line
        dx, dy = bx - ax, by - ay
        for i in range(int((min(ax, bx) - RADIUS - minx) // SPACING), int((max(ax, bx) + RADIUS - minx) // SPACING) + 1):
            for j in range(int((min(ay, by) - RADIUS - miny) // SPACING), int((max(ay, by) + RADIUS - miny) // SPACING) + 1):
                px, py = minx + (i + 0.5) * SPACING, miny + (j + 0.5) * SPACING
                t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
                if math.hypot(px - ax - t * dx, py - ay - t * dy) < RADIUS:
                    floor.pop((i, j), None)
    return [(i, j, f) for (i, j), f in floor.items()]


def dungeon(target, work):
    folder = work / "maps" / re.sub(r"\W", "_", target)
    folder.mkdir(parents=True, exist_ok=True)
    dump = folder / "nodes.txt"
    if dump.exists():
        dump.unlink()
    res = subprocess.run([CONVERTER, target, "--out", str(folder), "--arena2", ARENA2], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, errors="replace", env={**os.environ, "DD_PICKUP_DUMP": str(dump)})
    if not dump.exists():
        print(f"{target}: no map (exit {res.returncode})")
        return None
    rows = [line.split() for line in dump.read_text().splitlines()]
    # -2 is floor the pickup rule ignores (sealed pockets), so it is ignored here too.
    rows = [r for r in rows if r[3] != "-2"]
    i0, j0 = min(int(r[0]) for r in rows), min(int(r[1]) for r in rows)
    nodes = [((int(r[0]) - i0) // 2, (int(r[1]) - j0) // 2, int(r[2])) for r in rows]
    out = segment(nodes, [int(r[4]) for r in rows])
    # The converter's own room patches, to check this script's copy of the rule.
    sizes = {}
    for r in rows:
        if int(r[3]) >= 0:
            sizes[r[3]] = sizes.get(r[3], 0) + 1
    out["converter_room_patches"] = sum(1 for n in sizes.values() if n >= MIN_ROOM)
    out["converter_rooms"] = sum(max(1, round(n / ROOM_NODES)) for n in sizes.values() if n >= MIN_ROOM)
    for line in res.stdout.splitlines():
        m = re.match(r"pickups: (\d+) placed", line)
        if m:
            out["pickups"] = int(m[1])
            types = re.search(r"types (.*?), lean", line)
            out["types"] = {t.rsplit("x", 1)[0]: int(t.rsplit("x", 1)[1]) for t in types[1].split()} if types else {}
        m = re.match(r"treasure: (\d+) treasure markers", line)
        if m:
            out["treasure"] = int(m[1])
        m = re.match(r"enemies: (\d+) encounter markers", line)
        if m:
            out["enemies"] = int(m[1])
    return out


def main():
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    lumps = wad_lumps(DOOM)
    result = {"doom": {}, "daggerfall": {}}
    for n in range(1, 10):
        result["doom"][f"E2M{n}"] = segment(doom_nodes(lumps, f"E2M{n}"))
        print(f"E2M{n}", result["doom"][f"E2M{n}"], flush=True)
    listing = subprocess.run([CONVERTER, "--list-main", "--list-all", "--arena2", ARENA2], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, errors="replace").stdout
    ids = [m[1] for m in re.finditer(r"MAIN (\d+) .*hasDungeon=True", listing)]
    picked = ["Privateer's Hold"] + [f"#{i}" for i in ids[::max(1, len(ids) // count)][:count]]
    print(len(ids), "dungeons listed; converting", len(picked), flush=True)
    for target in picked:
        out = dungeon(target, work)
        if out:
            result["daggerfall"][target] = out
            print(target, out, flush=True)
        (work / "rooms.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
