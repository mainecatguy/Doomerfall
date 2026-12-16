"""Extraction Playtest start spot clear of enemies (card extractionstart 01).

Usage: python clear_check.py --out <dir outside the repo> [--from <extraction_check.py out dir>] [--uzdoom <exe>]
                             [--timeout 40] ("#<map id>" | "<name>") ...
Each dungeon is converted as extraction_check.py does (or copied from --from, an earlier extraction_check.py --out), then
loaded in UZDoom with the Doomerfall mod and clear_zscript.zs, which spawns dormant Zombiemen listed by this script:
  none        flag on, no monsters: the spot card extraction 02 picks (S0).
  near        flag on, three monsters within 10 feet of S0: another spot, with nobody near, nobody killed.
  everywhere  flag on, a monster within 60 units of every walk spot (so no spot is clear): S0, with the monsters near
              it killed and nobody living within 10 feet on the tic the player arrives. (Later counts are shown only:
              these crowded test monsters, spawned into each other, get pushed about, some into the radius.)
  off         flag off, monsters everywhere: the entrance start as before, nobody killed.
Every spot must also walk to the entrance in the converter's walk graph (extraction_check.walk_out). Every Doom run goes
through quiet_run.py with a private config. Writes <out>/clear_check.txt; exits 1 if any dungeon fails.
"""
import argparse
import collections
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extraction_check as ec  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
UZDOOM = r"D:\dev\DoomDaggerfall-build\uzdoom-extractionstart\Release\uzdoom.exe"
RADIUS = 10 * 0.3048 * 30
COVER = 60  # every walk spot gets a monster within this many units across (and 40 up or down)


def run(args, folder, slug, name, flag, spawns):
    pk3 = os.path.join(folder, f"spawns-{name}.pk3")
    with zipfile.ZipFile(pk3, "w") as z:
        z.writestr("DDCLRSPN", "".join(f"{x:.1f} {y:.1f} {zz:.1f}\n" for x, y, zz in spawns))
    log = os.path.join(folder, f"log-clear-{name}.txt")
    if os.path.exists(log):
        os.remove(log)
    files = [os.path.join(folder, slug + s) for s in (".wad", "_mesh.pk3", "_doors.pk3")] + [ec.MOD, os.path.join(args.out, "clear.pk3"), pk3]
    command = [sys.executable, ec.QUIET, "--timeout", str(args.timeout), "--cwd", folder, "--", args.uzdoom, "-iwad", ec.IWAD,
               "-stdout", "-file", *files, "-config", os.path.join(folder, "check.ini"), "-skill", "3",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
               "+set", "dd_extraction_playtest", "1" if flag else "0", "+logfile", f"clear-{name}", "+map", "MAP01"]
    with open(os.path.join(folder, f"console-clear-{name}.txt"), "w") as console:
        process = subprocess.Popen(command, stdout=console, stderr=subprocess.STDOUT)
        began, text = time.time(), ""
        while process.poll() is None and time.time() - began < args.timeout + 5:
            time.sleep(0.5)
            if os.path.exists(log):
                text = open(log, errors="replace").read()
                if "DDCLEARCHECK DONE" in text or "while compiling" in text or "Script error" in text or "Execution could not continue" in text:
                    break
        if process.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            process.wait()
    return open(log, errors="replace").read() if os.path.exists(log) else ""


def cover(nodes):
    """Monsters so that every walk spot has one within COVER across and 40 up or down."""
    cells = collections.defaultdict(list)
    out = []
    for x, y, f, _ in nodes.values():
        cx, cy = int(x // COVER), int(y // COVER)
        if any(abs(px - x) <= COVER / 1.5 and abs(py - y) <= COVER / 1.5 and abs(pz - f) <= 40
               for i in (-1, 0, 1) for j in (-1, 0, 1) for px, py, pz in cells[(cx + i, cy + j)]):
            continue
        cells[(cx, cy)].append((x, y, f))
        out.append((x, y, f))
    return out


def result(text):
    m = re.search(r"DDCLEARCHECK pos (\S+) (\S+) (\S+) fits (\d) standing (\d) room (\d) near (\d+) living (\d+) dead (\d+) of (\d+) arrival tic (-?\d+) near (-?\d+)", text)
    if not m:
        return None
    v = m.groups()
    return dict(x=float(v[0]), y=float(v[1]), z=float(v[2]), body=v[3:6] == ("1", "1", "1"), near=int(v[6]), living=int(v[7]),
                dead=int(v[8]), spawned=int(v[9]), arrival=int(v[10]), arrivalNear=int(v[11]))


def node_at(nodes, x, y):
    return min(nodes, key=lambda n: (nodes[n][0] - x) ** 2 + (nodes[n][1] - y) ** 2)


def check(ident, args):
    slug = "".join(c for c in ident if c.isalnum()).lower()
    folder = os.path.join(args.out, slug)
    os.makedirs(folder, exist_ok=True)
    if args.source and not os.path.exists(os.path.join(folder, slug + ".wad")):
        for name in os.listdir(os.path.join(args.source, slug)):
            if name.startswith(slug) and os.path.isfile(os.path.join(args.source, slug, name)):
                shutil.copy(os.path.join(args.source, slug, name), folder)
    error = ec.convert(args.converter, ident, folder, slug, True)
    if error:
        return "ERROR", error
    with open(os.path.join(folder, "check.ini"), "w", newline="\n") as f:
        f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\n")
    graph = ec.load_graph(folder, slug)
    nodes, start = graph[0], graph[2]
    lines = []

    def scenario(name, flag, spawns):
        text = run(args, folder, slug, name, flag, spawns)
        bad = [l for l in text.splitlines() if "Script error" in l or "Execution could not continue" in l or "VM execution aborted" in l]
        r = result(text)
        if bad or not r:
            raise RuntimeError(f"{name}: {' | '.join(bad[:2]) or 'no check result'}")
        chosen = re.search(r"DDEXTRACT start node (\d+)", text)
        r["node"] = int(chosen.group(1)) if chosen else None
        r["text"] = text
        r["kills"] = len(re.findall(r"DDEXTRACT kill .*: dead", text))
        lines.append(f"{name}: node {r['node']} pos {r['x']:.0f},{r['y']:.0f},{r['z']:.0f} near on arrival (tic {r['arrival']}) {r['arrivalNear']}, at the check {r['near']}; dead {r['dead']}/{r['spawned']} kills {r['kills']}"
                     + "".join(" | " + l.split("DDEXTRACT ", 1)[1] for l in text.splitlines() if "DDEXTRACT clear" in l or "DDEXTRACT no clear" in l))
        return r

    def walks(r, name):
        if r["node"] is None:
            raise AssertionError(f"{name}: no spot chosen")
        if not r["body"]:
            raise AssertionError(f"{name}: the body does not stand at the spot")
        w = ec.walk_out(graph, r["node"])
        if w is None:
            raise AssertionError(f"{name}: node {r['node']} has no walk to the entrance")
        lines[-1] += f"; walk out {w[0]} steps"

    try:
        none = scenario("none", True, [])
        walks(none, "none")
        s0 = none["node"]
        x0, y0, f0 = nodes[s0][0], nodes[s0][1], nodes[s0][2]
        near = scenario("near", True, [(x0 + 30, y0, f0), (x0 - 50, y0 + 20, f0), (x0, y0 - 75, f0)])
        walks(near, "near")
        if near["node"] == s0 or near["arrivalNear"] or near["near"] or near["dead"] or "DDEXTRACT clear" not in near["text"]:
            raise AssertionError(f"near: expected another clear spot with nobody killed ({lines[-1]})")
        crowd = cover(nodes)
        every = scenario("everywhere", True, crowd)
        walks(every, "everywhere")
        if every["node"] != s0 or every["arrivalNear"] != 0 or every["kills"] < 1 or "DDEXTRACT no clear spot" not in every["text"]:
            raise AssertionError(f"everywhere: expected S0 with its neighbours killed ({lines[-1]})")
        off = scenario("off", False, crowd)
        moved = ((off["x"] - nodes[start][0]) ** 2 + (off["y"] - nodes[start][1]) ** 2) ** 0.5
        if "DDEXTRACT" in off["text"].replace("DDEXTRACTCHECK", "") or off["dead"] or moved > 64:
            raise AssertionError(f"off: expected the entrance start and nobody killed ({lines[-1]}, {moved:.0f} from the entrance)")
    except (AssertionError, RuntimeError) as e:
        return "FAIL", f"{e} || " + " || ".join(lines)
    return "PASS", " || ".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--from", dest="source")
    parser.add_argument("--uzdoom", default=UZDOOM)
    parser.add_argument("--converter", default=ec.CONVERTER)
    parser.add_argument("--timeout", type=int, default=40)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    with zipfile.ZipFile(os.path.join(args.out, "clear.pk3"), "w") as z:
        z.writestr("zscript.txt", open(os.path.join(HERE, "clear_zscript.zs"), encoding="utf-8").read())
        z.writestr("mapinfo.txt", 'GameInfo\n{\n\tAddEventHandlers = "DDClearCheck"\n}\n')
    rows = []
    for ident in args.names:
        status, text = check(ident, args)
        rows.append(f"{status} {ident}: {text}")
        print(rows[-1], flush=True)
    summary = f"checked {len(rows)}: pass {sum(r.startswith('PASS') for r in rows)}"
    print(summary)
    open(os.path.join(args.out, "clear_check.txt"), "w").write("\n".join(rows) + "\n" + summary + "\n")
    return 0 if all(r.startswith("PASS") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
