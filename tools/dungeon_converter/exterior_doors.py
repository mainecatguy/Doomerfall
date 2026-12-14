"""Door and gate access check for a converted exterior, in UZDoom alone: can the player walk to and use every building
door and dungeon entrance that Daggerfall's own walk reaches, and walk through every gate frame?

Usage: python tools/dungeon_converter/exterior_doors.py <dir> --slug <slug> [--map DDT09183] [--cell 32] [--wad <map>]
The dir is the --out of a runtime conversion: DungeonConverter --group <id> --ddt <file> --out <dir> --fidelity, which
keeps <slug>.wad (the raster map), exact/<slug>.wad (the exact-shape map the game loads), <slug>.doors.txt,
<slug>.gates.txt and <slug>.doorreach.txt there. Check the game's map with --wad <dir>/exact/<slug>.wad.

<slug>.doors.txt is written by the converter with --fidelity (the DDDOORS lines: kind target index x y z nx ny). Gate
leaves come from DFGATES in the mesh package (only the data is read; the package is not loaded, because its script no
longer compiles against the current engine and the gate leaves are door objects that do not depend on the map).

Doors: the player (radius 10.5) is flooded over the map on a --cell grid with the engine's TryMove (--step sub-steps,
the engine's own step-up and drop rules, 3D floors followed, up to two floors per cell) from the map start, the cells
along the map's edge, and each gate frame. A door is usable when a reached floor is where the game's Use accepts it
(dd_treadmill.cpp CanUse): within 96 units across and 96 in height, on the door's front side. There is no sight test,
because the game has none.
<slug>.doorreach.txt (CityFidelity.cs DoorReach, written when the Daggerfall side is built rather than read from the
fidelity cache) says which doors Daggerfall's walk reaches by the same rule. A door fails when Daggerfall's walk reaches
it and the Doom flood does not. Doors neither walk reaches (tower doors on the city wall, upper floors reached only by
climbing or levitation) are listed, not failed. Without the file, every door Doom does not reach fails.
Known false failures (work/notes/20261214-113042.md): on group 9183's exact map the flood misses Castle Daggerfall's
front stair (doors 796, 797) and the southern village at -512 (doors 859-871); in the real game the player walks to
both and Use takes the door.
Gates: the player must walk the engine's TryMove from 96 units on one side of the frame to 96 on the other.
Run it on the maps before and after a collision change and compare. Output is derived from game data; keep it outside
the repo.
"""
import argparse
import glob
import os
import subprocess
import sys
import zipfile

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
UZDOOM = r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"

ZSCRIPT = """version "4.10"
class DFDoorCheck : EventHandler
{
	const REACH = 96;	// dd_treadmill.cpp USE_REACH, in both CanUse tests
	const NONE = -1e9;
	const CELL = @CELL@;
	const STEP = @STEP@;	// TryMove sub-step between cell centres
	int w, h, overflow;
	double x0, y0;
	Array<int> queue;
	Array<double> zA, zB, queueZ;	// floors kept exact: a floor rounded down starts the next move inside a 3D floor

	bool Walk(PlayerPawn mo, Vector2 from, Vector2 to, double z)
	{
		mo.SetOrigin((from, z), false);
		mo.SetZ(mo.floorz);
		mo.vel = (0, 0, 0);
		if (!mo.TestMobjLocation()) return false;
		Vector2 d = to - from;
		int steps = int(d.Length() / 4);
		for (int s = 1; s <= steps; s++)
		{
			mo.SetZ(mo.floorz);
			if (!mo.TryMove(from + d * (double(s) / steps), 1)) return false;
		}
		return true;
	}
	// From the floor at (from, z) to the next cell's centre; the player is left on the floor it reached.
	bool Move(PlayerPawn mo, Vector2 from, double z, Vector2 to)
	{
		mo.SetOrigin((from, z + 1), false);	// a hair above the floor, or a 3D floor's top is not found as the floor
		int steps = int(ceil((to - from).Length() / STEP));
		for (int s = 1; s <= steps; s++)
		{
			mo.SetZ(mo.floorz);
			if (!mo.TryMove(from + (to - from) * (double(s) / steps), 1)) return false;
		}
		mo.SetZ(mo.floorz);
		return true;
	}
	Vector2 Center(int c) { return (x0 + (c % w + 0.5) * CELL, y0 + (c / w + 0.5) * CELL); }
	void Visit(int c, double z)
	{
		if ((zA[c] != NONE && abs(zA[c] - z) <= 16) || (zB[c] != NONE && abs(zB[c] - z) <= 16)) return;
		if (zA[c] == NONE) zA[c] = z; else if (zB[c] == NONE) zB[c] = z; else { overflow++; return; }
		queue.Push(c);
		queueZ.Push(z);
	}
	void Seed(PlayerPawn mo, Vector2 p)
	{
		int cx = int((p.x - x0) / CELL), cy = int((p.y - y0) / CELL);
		if (cx < 0 || cy < 0 || cx >= w || cy >= h) return;
		Vector2 c = Center(cx + cy * w);
		mo.SetOrigin((c, level.PointInSector(c).floorplane.ZatPoint(c)), false);
		mo.SetZ(mo.floorz);
		if (mo.TestMobjLocation()) Visit(cx + cy * w, mo.floorz);
	}
	override void WorldTick()
	{
		if (level.maptime != 5) return;
		let mo = players[0].mo;
		Vector2 start = mo.pos.xy;
		mo.A_SetSize(10.5, mo.height);
		mo.bNOGRAVITY = true;
		Array<String> rows;
		Wads.ReadLump(Wads.CheckNumForName("DFDOORS", Wads.ns_global)).Split(rows, "\\n", TOK_SKIPEMPTY);

		// Gates: walk through each frame.
		int gates = 0, gatesOk = 0;
		String failed = "";
		Array<double> gateAt;
		for (int i = 0; i < rows.Size(); i++)
		{
			Array<String> f;
			rows[i].Split(f, " ");
			if (f[0] != "gate") continue;
			Vector2 c = (f[1].ToDouble(), f[2].ToDouble()), n = (f[4].ToDouble(), f[5].ToDouble());
			double z = f[3].ToDouble() + 8;
			gates++;
			gateAt.Push(c.x); gateAt.Push(c.y);
			if (Walk(mo, c - n * 96, c + n * 96, z) || Walk(mo, c + n * 96, c - n * 96, z)) gatesOk++; else failed.AppendFormat(" gate%d", i);
		}

		// The flood.
		x0 = y0 = 1e9;
		double x1 = -1e9, y1 = -1e9;
		for (int i = 0; i < level.Vertexes.Size(); i++)
		{
			let v = level.Vertexes[i].p;
			x0 = min(x0, v.x); y0 = min(y0, v.y); x1 = max(x1, v.x); y1 = max(y1, v.y);
		}
		w = int((x1 - x0) / CELL) + 1;
		h = int((y1 - y0) / CELL) + 1;
		zA.Resize(w * h); zB.Resize(w * h);
		for (int i = 0; i < w * h; i++) zA[i] = zB[i] = NONE;
		Seed(mo, start);
		for (int i = 0; i < gateAt.Size(); i += 2) Seed(mo, (gateAt[i], gateAt[i + 1]));
		int border = int(ceil(24.0 / CELL));	// a cell centre this far in clears the map's outer lines
		for (int cy = 0; cy < h; cy++)
			for (int cx = 0; cx < w; cx++)
				if (cx <= border || cy <= border || cx >= w - 1 - border || cy >= h - 1 - border) Seed(mo, Center(cx + cy * w));
		int seeds = queue.Size();
		for (int head = 0; head < queue.Size(); head++)
		{
			int c = queue[head];
			Vector2 from = Center(c);
			for (int k = 0; k < 4; k++)
			{
				int cx = c % w + (k == 0 ? 1 : k == 1 ? -1 : 0), cy = c / w + (k == 2 ? 1 : k == 3 ? -1 : 0);
				if (cx < 0 || cy < 0 || cx >= w || cy >= h) continue;
				if (Move(mo, from, queueZ[head], Center(cx + cy * w))) Visit(cx + cy * w, mo.floorz);
			}
		}

		// Doors, by the game's Use rule.
		int doors = 0, doorsOk = 0;
		for (int i = 0; i < rows.Size(); i++)
		{
			Array<String> f;
			rows[i].Split(f, " ");
			if (f[0] == "gate") continue;
			Vector2 at = (f[3].ToDouble(), f[4].ToDouble()), n = (f[6].ToDouble(), f[7].ToDouble());
			double z = f[5].ToDouble();
			doors++;
			bool good = false;
			int r = REACH / CELL + 1, ax = int((at.x - x0) / CELL), ay = int((at.y - y0) / CELL);
			for (int gy = ay - r; gy <= ay + r && !good; gy++)
				for (int gx = ax - r; gx <= ax + r && !good; gx++)
				{
					if (gx < 0 || gy < 0 || gx >= w || gy >= h || zA[gx + gy * w] == NONE) continue;
					Vector2 d = Center(gx + gy * w) - at;
					if (d.Length() > REACH || (d dot n) < 0) continue;
					good = abs(zA[gx + gy * w] - z) <= REACH || (zB[gx + gy * w] != NONE && abs(zB[gx + gy * w] - z) <= REACH);
				}
			if (good) doorsOk++; else failed.AppendFormat(" door%d", i);
		}
		Console.Printf("DFDOORS flood cell %d grid %dx%d seeds %d floors reached %d third floors dropped %d", CELL, w, h, seeds, queue.Size(), overflow);
		Console.Printf("DFDOORS doom doors %d ok %d gates %d ok %d failed%s", doors, doorsOk, gates, gatesOk, failed);
	}
}
"""

parser = argparse.ArgumentParser()
parser.add_argument("dir")
parser.add_argument("--slug", required=True)
parser.add_argument("--timeout", type=int, default=150)
parser.add_argument("--map", default="MAP01")
parser.add_argument("--cell", type=int, default=32, help="flood grid in map units; 16 finds narrower gaps and takes about four times as long")
parser.add_argument("--step", type=int, default=4, help="TryMove sub-step in map units (the old walk used 4)")
parser.add_argument("--wad",help="the map to check; default <dir>/<slug>.wad (the raster map). The game's exact-shape map is <dir>/exact/<slug>.wad")
args = parser.parse_args()
base = os.path.abspath(args.dir)
wad = os.path.abspath(args.wad) if args.wad else os.path.join(base, args.slug + ".wad")
print("map:", wad)
work = os.path.join(base, "doors")
harness = os.path.join(work, "harness")
os.makedirs(harness, exist_ok=True)
rows = [l.strip() for l in open(os.path.join(base, args.slug + ".doors.txt")) if l.strip()]
door_count = len(rows)
gate_file = os.path.join(base, args.slug + ".gates.txt")  # written beside the map by a --group --fidelity conversion
gate_text = open(gate_file).read() if os.path.exists(gate_file) else zipfile.ZipFile(os.path.join(base, args.slug + "_mesh.pk3")).read("DFGATES").decode()
gates = [l.split() for l in gate_text.splitlines() if l.strip()]
for a, b in zip(gates[0::2], gates[1::2]):  # slot pivotX pivotY pivotZ ...; the two leaves of a gate are consecutive
    ax, ay, bx, by = float(a[1]), float(a[2]), float(b[1]), float(b[2])
    dx, dy = bx - ax, by - ay
    length = (dx * dx + dy * dy) ** 0.5 or 1
    rows.append(f"gate {(ax + bx) / 2:.2f} {(ay + by) / 2:.2f} {float(a[3]):.2f} {-dy / length:.4f} {dx / length:.4f}")
with open(os.path.join(harness, "DFDOORS"), "w", newline="\n") as f:
    f.write("\n".join(rows) + "\n")
with open(os.path.join(harness, "zscript.zs"), "w", newline="\n") as f:
    f.write(ZSCRIPT.replace("@CELL@", str(args.cell)).replace("@STEP@", str(args.step)))
with open(os.path.join(harness, "MAPINFO"), "w", newline="\n") as f:
    f.write('GameInfo\n{\n\tAddEventHandlers = "DFDoorCheck"\n}\n')
with open(os.path.join(work, "doom.ini"), "w", newline="\n") as f:
    f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\nwin_maximized=false\n")
with open(os.path.join(work, "run.cfg"), "w", newline="\n") as f:
    f.write("wait 40; quit\n")
for old in glob.glob(os.path.join(work, "*doors*.txt")):
    os.remove(old)
command = [sys.executable, QUIET, "--timeout", str(args.timeout), "--cwd", work, "--", UZDOOM,
           "-iwad", IWAD, "-file", wad, harness,
           "-config", os.path.join(work, "doom.ini"), "-noactivate", "-nosound", "-nomonsters", "-skill", "3",
           "+vid_fullscreen", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
           "+logfile", "doors.log", "+map", args.map, "+exec", "run.cfg"]
code = subprocess.run(command, capture_output=True).returncode
found = sorted(glob.glob(os.path.join(work, "*doors*.txt")), key=os.path.getmtime)[-1:]
lines = [l.strip() for l in open(found[0], errors="replace")] if found else []
for l in lines:
    if l.startswith("DFDOORS flood") or l.startswith("Script error") or "zscript.zs" in l:
        print(l)
doom = next((l.split() for l in lines if l.startswith("DFDOORS doom")), None)
if doom:
    gates_total, gates_ok = int(doom[7]), int(doom[9])
    doom_failed = {int(t[4:]) for t in doom[11:] if t.startswith("door")}
    gate_failed = [t for t in doom[11:] if t.startswith("gate")]
    reach_file = os.path.join(base, args.slug + ".doorreach.txt")
    if os.path.exists(reach_file):
        df = {int(p[0]): p[1] == "1" for p in (l.split() for l in open(reach_file)) if p}
        df_reached = {i for i in range(door_count) if df.get(i)}
        failed = sorted(df_reached & doom_failed)
        print(f"DFDOORS result doors {door_count} daggerfall-walk {len(df_reached)} ok {len(df_reached) - len(failed)} gates {gates_total} ok {gates_ok} failed"
              + "".join(f" door{i}" for i in failed) + "".join(" " + g for g in gate_failed))
        print("DFDOORS neither walk reaches:" + "".join(f" door{i}" for i in sorted(set(range(door_count)) - df_reached - (set(range(door_count)) - doom_failed))))
        print("DFDOORS Doom reaches, Daggerfall's walk does not:" + "".join(f" door{i}" for i in sorted(set(range(door_count)) - df_reached - doom_failed)))
    else:
        print(f"DFDOORS result doors {door_count} ok {door_count - len(doom_failed)} gates {gates_total} ok {gates_ok} failed"
              + "".join(f" door{i}" for i in sorted(doom_failed)) + "".join(" " + g for g in gate_failed) + " (no doorreach file: every door Doom misses fails)")
print(f"exit {code}")
sys.exit(0 if doom else 2)
