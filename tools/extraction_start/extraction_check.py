"""Extraction Playtest dungeon start (card extraction 02): does the flag put the player at the same spot every time, with
a walk back to the entrance, and does a launch without the flag keep the entrance start?

Usage: python extraction_check.py --out <dir outside the repo> [--uzdoom <exe>] [--converter <exe>] [--reuse]
                                  [--timeout 40] ("#<map id>" | "<name>") ...
Each dungeon is converted with the game's exact-shape collision plus its door package (--export-mesh), then loaded
three times in UZDoom with the Doomerfall mod and check_zscript.zs: flag on, flag on again, flag off. Every Doom run
goes through quiet_run.py with a private config. Then this script checks the chosen spot itself, apart from the mod's
code: a walk from it to the entrance in the converter's walk graph (<slug>.points.txt), through doors that do not
start locked (DFDOORS in <slug>_doors.pk3). Writes <out>/extraction_check.txt; exits 1 if any dungeon fails.
"""
import argparse
import collections
import math
import os
import re
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
MOD = os.path.join(REPO, "mods", "doomerfall", "src")
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
UZDOOM = r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe"
CONVERTER = r"D:\dev\DoomDaggerfall-build\play-20261214\play-data\converter\DungeonConverter.exe"
PAD, WALKER = 2, 56  # DoomerfallExtractionStart.DoorPad and WalkerHeight


def convert(converter, ident, folder, slug, reuse):
    files = [os.path.join(folder, slug + s) for s in (".wad", ".points.txt", "_mesh.pk3", "_doors.pk3")]
    if reuse and all(os.path.exists(f) for f in files):
        return None
    for extra in (["--exact-shape"], ["--export-mesh"]):
        r = subprocess.run([converter, ident, "--out", folder] + extra, capture_output=True, text=True, errors="replace")
        open(os.path.join(folder, "convert.log"), "a").write(r.stdout + r.stderr)
    missing = [f for f in files if not os.path.exists(f)]
    return f"conversion left out {missing}" if missing else None


def run_doom(args, folder, slug, name, flag):
    log = os.path.join(folder, f"log-{name}.txt")
    if os.path.exists(log):
        os.remove(log)
    files = [os.path.join(folder, slug + s) for s in (".wad", "_mesh.pk3", "_doors.pk3")] + [MOD, os.path.join(args.out, "check.pk3")]
    command = [sys.executable, QUIET, "--timeout", str(args.timeout), "--cwd", folder, "--", args.uzdoom, "-iwad", IWAD,
               "-stdout", "-file", *files, "-config", os.path.join(folder, "check.ini"), "-nomonsters", "-skill", "3",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
               "+set", "dd_extraction_playtest", "1" if flag else "0", "+logfile", name, "+map", "MAP01"]
    with open(os.path.join(folder, f"console-{name}.txt"), "w") as console:
        process = subprocess.Popen(command, stdout=console, stderr=subprocess.STDOUT)
        began, text = time.time(), ""
        while process.poll() is None and time.time() - began < args.timeout + 5:
            time.sleep(0.5)
            if os.path.exists(log):
                text = open(log, errors="replace").read()
                if "DDEXTRACTCHECK DONE" in text or "Script error" in text or "Execution could not continue" in text:
                    break
        if process.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            process.wait()
    return open(log, errors="replace").read() if os.path.exists(log) else ""


def load_graph(folder, slug):
    nodes, edges, start = {}, [], None
    for line in open(os.path.join(folder, slug + ".points.txt")):
        f = line.split()
        if not f:
            continue
        if f[0] == "S":
            start = int(f[1])
        elif f[0] == "N":
            nodes[int(f[1])] = (float(f[2]), float(f[3]), int(f[4]), int(f[7]))
        elif f[0] == "E":
            edges.append((int(f[1]), int(f[2]), int(f[3])))
    with zipfile.ZipFile(os.path.join(folder, slug + "_doors.pk3")) as z:
        name = next(n for n in z.namelist() if n.upper().endswith("DFDOORS") or n.upper().endswith("DFDOORS.TXT"))
        doors = [l.split() for l in z.read(name).decode("utf-8", "replace").splitlines() if l.strip()]
    locked = [world_box(d) for d in doors if len(d) >= 13 and int(d[12]) > 0]
    return nodes, edges, start, locked, len(doors)


def world_box(d):
    """The closed leaf's box: DFDOORS gives it relative to the hinge, turned by the closed angle (DFDoor.ToWorld)."""
    px, py, pz, angle, lx0, lx1, ly0, ly1, z0, z1 = (float(v) for v in d[1:11])
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    xs = [px + lx * c - ly * s for lx in (lx0, lx1) for ly in (ly0, ly1)]
    ys = [py + lx * s + ly * c for lx in (lx0, lx1) for ly in (ly0, ly1)]
    return min(xs), max(xs), min(ys), max(ys), pz + z0, pz + z1


def crosses_locked(a, b, locked):
    for x0, x1, y0, y1, z0, z1 in locked:
        if max(a[0], b[0]) < x0 - PAD or min(a[0], b[0]) > x1 + PAD or max(a[1], b[1]) < y0 - PAD or min(a[1], b[1]) > y1 + PAD:
            continue
        if max(a[2], b[2]) + WALKER <= z0 or min(a[2], b[2]) >= z1:
            continue
        return True
    return False


def walk_out(graph, node):
    """A forward search from the spot: the walk to the entrance, its length, and the doors on it."""
    nodes, edges, start, locked, _ = graph
    out = collections.defaultdict(list)
    for a, b, door in edges:
        if crosses_locked(nodes[a], nodes[b], locked):
            continue
        out[a].append((b, door))
    came = {node: None}
    queue = collections.deque([node])
    while queue:
        v = queue.popleft()
        if v == start:
            break
        for w, door in out[v]:
            if w not in came:
                came[w] = (v, door)
                queue.append(w)
    if start not in came:
        return None
    steps, doors, v = 0, 0, start
    while came[v] is not None:
        v, door = came[v]
        doors += door
        steps += 1
    reach = set()  # how many spots can walk out at all, to show the check is not trivial
    back = collections.defaultdict(list)
    for a, lst in out.items():
        for b, _ in lst:
            back[b].append(a)
    queue = collections.deque([start])
    reach.add(start)
    while queue:
        v = queue.popleft()
        for a in back[v]:
            if a not in reach:
                reach.add(a)
                queue.append(a)
    return steps, doors, len(reach)


def check(ident, args):
    slug = "".join(c for c in ident if c.isalnum()).lower()
    folder = os.path.join(args.out, slug)
    os.makedirs(folder, exist_ok=True)
    error = convert(args.converter, ident, folder, slug, args.reuse)
    if error:
        return "ERROR", error
    with open(os.path.join(folder, "check.ini"), "w", newline="\n") as f:
        f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\n")
    runs = {name: run_doom(args, folder, slug, name, flag) for name, flag in (("on1", True), ("on2", True), ("off", False))}
    for name, text in runs.items():
        bad = [l for l in text.splitlines() if "Script error" in l or "Execution could not continue" in l or "VM execution aborted" in l]
        if bad or "DDEXTRACTCHECK DONE" not in text:
            return "ERROR", f"run {name}: {' | '.join(bad[:2]) or 'no check result'}"
    chosen = [re.search(r"DDEXTRACT start node (\d+) .*", runs[n]) for n in ("on1", "on2")]
    if not all(chosen):
        other = re.search(r"DDEXTRACT .*", runs["on1"])
        return "FAIL", "flag on: no spot chosen" + (f" ({other.group(0)})" if other else "")
    nodes = [int(m.group(1)) for m in chosen]
    if nodes[0] != nodes[1]:
        return "FAIL", f"flag on: different spots on two entries ({nodes[0]}, {nodes[1]})"
    if "DDEXTRACT" in runs["off"].replace("DDEXTRACTCHECK", ""):
        return "FAIL", "flag off: the start moved"
    graph = load_graph(folder, slug)
    nodes_all, _, start, locked, door_count = graph
    walk = walk_out(graph, nodes[0])
    if walk is None:
        return "FAIL", f"node {nodes[0]}: no walk to the entrance (node {start}) in the walk graph"
    on = re.search(r"DDEXTRACTCHECK (.*)", runs["on1"]).group(1)
    off = re.search(r"DDEXTRACTCHECK (.*)", runs["off"]).group(1)
    sx, sy = nodes_all[start][0], nodes_all[start][1]
    px = re.search(r"pos (\S+) (\S+)", on)
    moved = ((float(px.group(1)) - sx) ** 2 + (float(px.group(2)) - sy) ** 2) ** 0.5
    body = re.search(r"fits 1 standing 1 room 1 walk [1-8]/8 water 0", on)
    if not body:
        return "FAIL", f"flag on: the body does not stand there ({on})"
    steps, doors, reach = walk
    reach_open = walk_out(graph[:3] + ([],) + graph[4:], start)[2]  # the same, with every door unlocked
    return "PASS", (f"spot node {nodes[0]}, {moved:.0f} units from the entrance, walk out {steps} steps through {doors} door edges; "
                    f"{reach} of {len(nodes_all)} spots walk out ({reach_open} if no door were locked); {len(locked)} of {door_count} doors start locked; "
                    f"{chosen[0].group(0)} || on: {on} || off: {off}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--uzdoom", default=UZDOOM)
    parser.add_argument("--converter", default=CONVERTER)
    parser.add_argument("--timeout", type=int, default=40)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    check_zs = open(os.path.join(HERE, "check_zscript.zs"), encoding="utf-8").read()
    with zipfile.ZipFile(os.path.join(args.out, "check.pk3"), "w") as z:
        z.writestr("zscript.txt", check_zs)
        z.writestr("mapinfo.txt", 'GameInfo\n{\n\tAddEventHandlers = "DDExtractCheck"\n}\n')
    rows = []
    for ident in args.names:
        status, text = check(ident, args)
        rows.append(f"{status} {ident}: {text}")
        print(rows[-1], flush=True)
    summary = f"checked {len(rows)}: pass {sum(r.startswith('PASS') for r in rows)}"
    print(summary)
    open(os.path.join(args.out, "extraction_check.txt"), "w").write("\n".join(rows) + "\n" + summary + "\n")
    return 0 if all(r.startswith("PASS") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
