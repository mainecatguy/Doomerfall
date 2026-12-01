"""Foliage across a location's exit: frames and nature flat counts from the tics around the town map -> overworld handoff.

Warps near a generated location on the overworld, waits until it is ready, steps into its entry band (handoff to the
location's map), then walks straight out along -x (west, facing away from the location) until the exit hands back to
the overworld, and keeps walking a little. Every tic it logs how many nature flats (DFNatureFlat) and location
billboards (DFCityFlat) stand in front of the player, and every tic it saves a screenshot (a screenshot shows the last frame drawn, which after a map load can be the old map's last frame).

    python tools/foliagepop/crossing.py --group 6021 [--exe ...] [--data <make_data.py output>] [--out <dir>]

A gap shows as a run of tics with far fewer flats in view right after the handoff. Output stays outside the repository.
"""
import argparse
import struct
import subprocess
import zipfile
from pathlib import Path

IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"

ZS = """version "4.14"
class FoliageCross : StaticEventHandler
{
	const TILE = 192.0;
	const HALF = 12288.0;
	int phase, timer, walked, after;
	double ex, ey;

	int CV(String n) { return CVar.FindCVar(n).GetInt(); }

	void Count(String tag, PlayerPawn p)
	{
		int nature = 0, city = 0, near = 0;
		Vector2 fwd = (cos(p.angle), sin(p.angle));
		let it = ThinkerIterator.Create("Actor", Thinker.MAX_STATNUM + 1, true);
		Actor a;
		while (a = Actor(it.Next()))
		{
			bool isNature = a.GetClassName() == 'DFNatureFlat', isCity = a.GetClassName() == 'DFCityFlat';
			if (!isNature && !isCity) continue;
			Vector2 d = a.pos.xy - p.pos.xy;
			double len = d.Length();
			if (len > @RADIUS@ || d dot fwd < len * 0.7) continue;	// in front, within about 45 degrees
			if (isNature) nature++; else city++;
			if (len < 8 * TILE) near++;
		}
		Console.Printf("FPC %s tic=%d map=%s maptime=%d intown=%d nature=%d city=%d near=%d pos=%.1f,%.1f", tag, timer, level.MapName, level.maptime, CV("dd_tm_intown"), nature, city, near, p.pos.x, p.pos.y);
	}

	override void WorldTick()
	{
		let p = players[0].mo;
		if (!p) return;
		timer++;
		bool inTown = CV("dd_tm_intown") != 0;
		switch (phase)
		{
		case 0:
			if (level.maptime < 5) break;
			CVar.FindCVar("dd_tm_warp").SetString("@START@");
			phase = 1; timer = 0;
			break;
		case 1:	// wait until the location is ready
			p.vel = (0, 0, 0);
			if (timer < 10 || level.maptime < 3 || inTown) break;
			if (CV("dd_tm_neareststate") != 3) { if (timer > 35 * 150) { Console.Printf("FPC FAIL location not ready"); phase = 9; } break; }
			if (timer < 60) break;
			ex = (@EX@ - CV("dd_tm_originx")) * TILE - HALF; ey = (@EY@ - CV("dd_tm_originy")) * TILE - HALF;
			p.SetOrigin((ex, ey, p.GetZAt(ex, ey, 0, GZF_ABSOLUTEPOS)), false);
			phase = 2; timer = 0;
			break;
		case 2:	// handoff to the location's map
			p.vel = (0, 0, 0);
			if (!inTown) { if (timer > 35 * 30) { Console.Printf("FPC FAIL no handoff"); phase = 9; } break; }
			if (level.maptime < 35) break;
			p.angle = @YAW@;
			Console.Printf("FPC entered %s", level.MapName);
			phase = 3; timer = 0;
			break;
		case 3:	// walk out west at running speed, through the exit handoff and on
			p.angle = @YAW@; p.pitch = 0;
			p.vel.x = -@SPEED@; p.vel.y = 0;
			Count(inTown ? "town" : "over", p);
			level.MakeScreenShot();
			if (!inTown) after++;
			if (after > 45 || timer > 35 * 20) { if (!after) Console.Printf("FPC FAIL no exit"); phase = 9; timer = 0; }
			break;
		case 9:
			if (timer == 5) { Console.Printf("FPC DONE"); level.ExitLevel(0, false); }
			break;
		}
	}
}
"""


def group_box(pk3, group):
    with zipfile.ZipFile(pk3) as z:
        name = next(n for n in z.namelist() if Path(n).stem.upper() == "DDGROUPS")
        data = z.read(name)
    assert data[:4] == b"DDG1"
    p = 8
    for g in range(struct.unpack_from("<i", data, 4)[0]):
        n, _ = struct.unpack_from("<hh", data, p)
        p += 4
        rects = [struct.unpack_from("<4i", data, p + 16 * i) for i in range(n)]
        p += 16 * n
        if g == group:
            return (min(r[0] for r in rects), max(r[1] for r in rects), min(r[2] for r in rects), max(r[3] for r in rects))
    raise SystemExit(f"no group {group}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=r"D:\dev\DoomDaggerfall-build\uzdoom-foliagepop\Release\uzdoom.exe")
    ap.add_argument("--data", default=r"D:\dev\DoomDaggerfall-build\foliagepop-data")
    ap.add_argument("--out", default=r"D:\dev\DoomDaggerfall-build\foliagepop-tests")
    ap.add_argument("--group", type=int, default=6021)
    ap.add_argument("--tag", default="")
    ap.add_argument("--yaw", default="180", help="facing while walking out west (0 looks back at the location)")
    ap.add_argument("--speed", type=float, default=16.0)
    ap.add_argument("--radius", type=float, default=40 * 192.0)
    ap.add_argument("--extra", nargs="*", default=[], help="more engine arguments")
    a = ap.parse_args()
    data = Path(a.data)
    x0, x1, y0, y1 = group_box(data / "ddruntime.pk3", a.group)
    cy = (y0 + y1) // 2
    out = Path(a.out) / (a.tag or f"g{a.group}")
    out.mkdir(parents=True, exist_ok=True)
    print(f"group {a.group} box x {x0}-{x1} y {y0}-{y1}")
    text = (ZS.replace("@START@", f"{x0 - 40} {cy}").replace("@EX@", f"{x0 - 8.5}").replace("@EY@", f"{cy + 0.5}")
            .replace("@RADIUS@", str(a.radius)).replace("@SPEED@", str(a.speed)).replace("@YAW@", a.yaw + ".0"))
    harness = out / "crossing.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FoliageCross" }\n')
    cache = Path(a.out) / "cache"
    cache.mkdir(exist_ok=True)
    log = out / "log-crossing.txt"
    for old in [log, *out.glob("*.png")]:
        old.unlink(missing_ok=True)
    game = [a.exe, "-iwad", IWAD, "-file", str(data / "ddruntime.pk3"), str(data / "overworld.pk3"), str(harness), "-config", str(out / "test.ini"),
            "-nosound", "-noautoload", "-nomonsters", "-skill", "3", "-ddtowncache", str(cache),
            "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", ARENA2, "+logfile", "crossing",
            "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
            "+vid_scalemode", "5", "+vid_scale_customwidth", "640", "+vid_scale_customheight", "360", "+screenblocks", "12", "+r_drawplayersprites", "0",
            "+enablescriptscreenshot", "1", "+screenshot_type", "png", "+screenshot_dir", str(out), *a.extra, "+map", "DDOVER01"]
    subprocess.run(["python", QUIET, "--cwd", str(out), "--timeout", "240", "--", *game])
    body = log.read_text(errors="replace") if log.exists() else ""
    for line in body.splitlines():
        if line.startswith("FPC") or "FATAL" in line or "Script error" in line or "DDTRANSITION" in line or "DDSTITCH" in line:
            print(line)
    print("frames:", len(list(out.glob("*.png"))), "in", out)


if __name__ == "__main__":
    main()
