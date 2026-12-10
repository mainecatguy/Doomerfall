"""No invisible enemies (owner, 2026-12-06): a save that already holds stealth monsters loads with them visible.

usage: python tools/no_invisible/run_test.py <uzdoom.exe> <workdir> [--mods DIR] [--wads DIR]

Builds a test WAD with two maps of the same layout: DDSINVIS (a Daggerfall map by name, as the converter's DDS*
dungeon maps are) and MAP01 (a standard map). Each has the player in one room and, in a sealed room the player cannot
see, DRLA monsters: three RLStealthChaingunguy (the owner's save54 had seven), RLStealthDoomImp, RLNightmareSpectre,
RLCyberneticSpectre, and two controls that stay as they are (RLSpectre, fuzzy, and RLFormerCommandoChaingun). Each map
is played to tic 70, saved, and the save is loaded. A test-only event handler in the WAD prints every monster's
STEALTH flag and alpha once a second. At tic 2 it undoes what Doomerfall does at spawn (takes DoomerfallStayVisible,
restores the class's STEALTH flag and render style), so the save is like one made before the fix. After the load, at
tic 100, it spawns an RLNightmareSpectreReborn (what a Nightmare Arch-vile's raise makes) and an RLStealthShotgunguy.
Pass: on DDSINVIS the stealth monsters are invisible before the save and fully visible after the load, and the two
spawned ones are visible; on MAP01 (a standard WAD map) nothing changes. Runs under quiet_run (private desktop).
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "monster_deaths"))
import monster_deaths as md  # noqa: E402

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']
# DRLAX itself logs a harmless 'Script error, "translation"' at startup, so only Doomerfall's own script errors count.
FATAL = re.compile(r'Script error, "doomerfall|doomerfall/src/zscript/\S+, line \d+|\bFatal error|VM execution aborted|'
                   r'Execution could not continue|Unhandled exception', re.I)
MONSTERS = [(30901, 'RLStealthChaingunguy', 3), (30902, 'RLStealthDoomImp', 1), (30903, 'RLNightmareSpectre', 1),
            (30904, 'RLCyberneticSpectre', 1), (30905, 'RLSpectre', 1), (30906, 'RLFormerCommandoChaingun', 1)]
INVISIBLE = {'RLStealthChaingunguy', 'RLStealthDoomImp', 'RLNightmareSpectre', 'RLCyberneticSpectre'}
SPAWNED = {'RLNightmareSpectreReborn', 'RLStealthShotgunguy'}   # made by the test handler at tic 100, after the load

ZSCRIPT = '''version "4.10"
class DDNoInvisibleTestDump : EventHandler
{
	override void WorldTick()
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		if (level.maptime == 2)    // make this a save from before the fix: undo what Doomerfall did at spawn
		{
			while (mo = Actor(it.Next()))
			{
				if (!mo.bIsMonster) continue;
				mo.TakeInventory("DoomerfallStayVisible", 1);
				let def = GetDefaultByType(mo.GetClass());
				mo.bStealth = def.bStealth;
				mo.A_SetRenderStyle(def.Alpha, def.GetRenderStyle());
			}
			return;
		}
		if (level.maptime == 100)  // after the load: monsters made in play (as an Arch-vile's raise makes a Reborn)
		{
			Actor.Spawn("RLNightmareSpectreReborn", (2900, 300, 0));
			Actor.Spawn("RLStealthShotgunguy", (2900, -300, 0));
			return;
		}
		if (level.maptime == 92)   // after the load (saved at 70): wake every monster so it runs its chase (fade) states
		{
			while (mo = Actor(it.Next()))
				if (mo.bIsMonster && players[0].mo) { mo.target = players[0].mo; mo.SetStateLabel("See"); }
			return;
		}
		if (level.maptime % 35 != 10) return;
		while (mo = Actor(it.Next()))
			if (mo.bIsMonster)
				Console.Printf("NOINVTEST map=%s t=%d %s stealth=%d alpha=%.2f", level.MapName, level.maptime,
					mo.GetClassName(), mo.bStealth, mo.Alpha);
	}
}
'''


def room(text, x0, y0, x1, y1, first_vertex, sector):
    for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0)):
        text.append(f"vertex {{ x = {x}.0; y = {y}.0; }}")
    for i in range(4):
        text.append(f"linedef {{ v1 = {first_vertex + i}; v2 = {first_vertex + (i + 1) % 4}; sidefront = {len([t for t in text if t.startswith('sidedef')])}; blocking = true; }}")
        text.append(f'sidedef {{ sector = {sector}; texturemiddle = "STONE2"; }}')
    text.append('sector { heightfloor = 0; heightceiling = 256; texturefloor = "FLAT5"; textureceiling = "CEIL3_5"; lightlevel = 224; }')


def map_lumps(name):
    text = ['namespace = "zdoom";']
    room(text, -256, -256, 256, 256, 0, 0)          # the player's room
    room(text, 2000, -512, 3000, 512, 4, 1)          # the sealed monster room
    text.append("thing { x = 0.0; y = 0.0; angle = 90; type = 1; skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; }")
    x = 2100
    for num, _, count in MONSTERS:
        for _ in range(count):
            text.append(f"thing {{ x = {x}.0; y = 0.0; angle = 180; type = {num}; skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; }}")
            x += 96
    return [(name, b""), ("TEXTMAP", "\n".join(text).encode()), ("ENDMAP", b"")]


def make_wad(path):
    nums = "\n".join(f"\t{n} = {c}" for n, c, _ in MONSTERS)
    mapinfo = f'gameinfo {{ AddEventHandlers = "DDNoInvisibleTestDump" }}\nDoomEdNums\n{{\n{nums}\n}}\n'
    md.write_wad(path, [("MAPINFO", mapinfo.encode()), ("ZSCRIPT", ZSCRIPT.encode())] + map_lumps("DDSINVIS") + map_lumps("MAP01"))


def launch(a, work, name, extra, timeout=40):
    log = work / f"log-{name}.txt"   # this build names +logfile <name> as log-<name>.txt in the working folder
    log.unlink(missing_ok=True)
    files = [os.path.join(a.mods, n) for n in DRLA] + [str(REPO / "mods" / "doomerfall" / "src"), str(work / "noinvis.wad")]
    args = [a.exe, "-iwad", os.path.join(a.wads, "DOOM2.WAD"), "-file", *files, "-noautoload", "-config", str(work / "noinvis.ini"),
            "-skill", "3", "+logfile", name,"+vid_fullscreen", "0", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+set", "save_dir", work.as_posix(), *extra]
    code = subprocess.call([sys.executable, QUIET, "--timeout", str(timeout), "--cwd", str(work), "--", *args],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    fatal = FATAL.findall(body)
    print(f"{name}: exit {code}, log {len(body)} bytes, fatal {fatal or 'none'}")
    return body, fatal


def rows(body, after_tic=0):
    out = []
    for m in re.finditer(r"NOINVTEST map=(\S+) t=(\d+) (\S+) stealth=(\d) alpha=([\d.]+)", body):
        if int(m.group(2)) > after_tic:
            out.append((m.group(1), int(m.group(2)), m.group(3), int(m.group(4)), float(m.group(5))))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("work")
    ap.add_argument("--mods", default=r"D:\dev\DoomDaggerfall\GameMods")
    ap.add_argument("--wads", default=r"D:\dev\DoomDaggerfall\GameResources\wads")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    make_wad(work / "noinvis.wad")
    checks = []
    for mapname, daggerfall in (("DDSINVIS", True), ("MAP01", False)):
        save = mapname.lower()
        zds = work / "doom.id.doom2.commercial" / f"{save}.zds"
        zds.unlink(missing_ok=True)
        before, f1 = launch(a, work, f"{save}-save", ["-ddtestsave", "70", save, "-ddtestquit", "90", "+map", mapname])
        after, f2 = launch(a, work, f"{save}-load", ["-ddtestquit", "190", "-loadgame", zds.name])
        # Stealth monsters spawn visible and fade out at 1.5/35 alpha a tic, so the state before the save is read once
        # settled (tic 45 and later). The load runs from tic 70; rows after tic 90 are past the load.
        b, l = rows(before, 40), rows(after, 90)
        checks.append((f"{mapname}: saved and loaded with no fatal error (save file {zds.exists()})", zds.exists() and not f1 and not f2))
        inv_before = [r for r in b if r[2] in INVISIBLE]
        seen = [r for r in inv_before if r[4] >= 0.35]
        checks.append((f"{mapname}: before the save every stealth/near-invisible monster is near invisible "
                       f"({len(inv_before)} rows, visible ones {seen[:3]})",
                       inv_before and all(r[4] < 0.35 for r in inv_before)))
        inv_after = [r for r in l if r[2] in INVISIBLE]
        others = [r for r in l if r[2] not in INVISIBLE | SPAWNED]
        made = [r for r in l if r[2] in SPAWNED and r[1] > 105]
        if daggerfall:
            dim = [r for r in made if r[4] < 0.85 or r[3]]
            checks.append((f"{mapname}: monsters made after the load (a raised RLNightmareSpectreReborn, an RLStealthShotgunguy) "
                           f"are visible ({len(made)} rows, dim ones {dim[:3]})", len({r[2] for r in made}) == 2 and not dim))
        else:
            st = [r for r in made if r[2] == 'RLStealthShotgunguy']
            checks.append((f"{mapname}: a monster made on a standard map keeps STEALTH ({len(st)} rows)", st and all(r[3] == 1 for r in st)))
        if daggerfall:
            # Rows from tic 115 on are taken while they chase (woken at 92), when the Spectres' own fade code runs.
            dim = [r for r in inv_after if r[4] < 0.85 or r[3]]
            checks.append((f"{mapname}: after the load every one of them stays visible while chasing, STEALTH cleared "
                           f"({len(inv_after)} rows, {len({r[2] for r in inv_after})} classes, dim ones {dim[:3]})",
                           len({r[2] for r in inv_after}) == len(INVISIBLE) and not dim))
        else:
            st = [r for r in inv_after if r[2].startswith('RLStealth')]
            checks.append((f"{mapname}: a standard map is left alone, its STEALTH monsters keep the flag ({len(st)} rows)",
                           st and all(r[3] == 1 for r in st)))
        checks.append((f"{mapname}: the controls (RLSpectre, RLFormerCommandoChaingun) are loaded and unchanged ({len(others)} rows)",
                       len({r[2] for r in others}) == 2 and all(r[3] == 0 for r in others)))
    failed = 0
    for name, ok in checks:
        failed += not ok
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{len(checks) - failed}/{len(checks)} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
