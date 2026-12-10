"""Blocked monsters: checks in the game that each class blocked as "invisible" really turns invisible or nearly so.

usage: python tools/blocked_monsters/verify_invisible.py <uzdoom.exe> <workdir> [--mods DIR] [--wads DIR]
       [--chcompat PK3] [--only CLASS,CLASS] [--jobs N]

For every 'block <class> invisible' line in mods/doomerfall/src/doomerfall_encounters.txt, plus controls that must stay
visible (stock Spectre, RLSpectre, BlackSpectre2, RLNightmareImp, RLFormerCommandoChaingun), one launch: Colourful Hell
+ DRLA + DRLAX + ch-compat + Doomerfall (the project load order), DOOM2.WAD, a test map named MAP01 (a standard map,
so Doomerfall's reveal stays off and the class behaves as its mod made it). The player stands in god mode at one end
of a long lit room; at tic 5 one monster of the class is spawned 1400 units away facing the player, given the player
as its target and woken. A test-only event handler in the test WAD prints the monster's alpha, render style, STEALTH
flag, current state (spawn, see, missile, melee, pain) and distance every 5 tics; at tic 315 it is hurt for 1 point
(pain can reveal a STEALTH monster). From tic 160 to 300 the player waits in a sealed closet the monster cannot see
into (some classes cloak only while no player can see them: Colourful Hell's AbyssLSoul2, DRLA's Nightmare Imp), then
returns to the room. The run quits at tic 455 (13 s). Each launch runs under quiet_run.

How visible a sample is ("seen"): render style None is 0; a STEALTH monster, or a translucent, additive or other
alpha-using style, is its alpha; Normal style without STEALTH is 1 (the renderer ignores alpha); Fuzzy is 1 (the
shimmer). A class "vanishes" when a run of at least 1 s (7 samples) is below 0.35 or a quarter of its samples are;
"dims briefly" when only shorter dips are; "never vanishes" when no sample is below 0.35.
Writes workdir/verify.md (a table) and workdir/<class>.log.
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "monster_deaths"))
import monster_deaths as md  # noqa: E402

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']
CH = 'ColourfulHell_1_04.pk3'
CONTROLS = ['Spectre', 'RLSpectre', 'BlackSpectre2', 'RLNightmareImp', 'RLFormerCommandoChaingun']
FATAL = re.compile(r'Script error, "doomerfall|doomerfall/src/zscript/\S+, line \d+|\bFatal error|VM execution aborted|'
                   r'Execution could not continue|Unhandled exception', re.I)
STYLE = {0: 'None', 1: 'Normal', 2: 'Fuzzy', 3: 'SoulTrans', 4: 'OptFuzzy', 5: 'Stencil', 6: 'Translucent', 7: 'Add',
         8: 'Shaded', 9: 'TranslucentStencil', 10: 'Shadow', 11: 'Subtract', 12: 'AddStencil', 13: 'AddShaded'}

ZSCRIPT = '''version "4.10"
class DDBlockedVerify : EventHandler
{
	Actor mo;
	bool spawned;

	override void WorldTick()
	{
		let p = players[0].mo;
		if (!p) return;
		if (level.maptime == 3) players[0].cheats |= CF_GODMODE;
		if (level.maptime == 5)
		{
			Name n = CVar.FindCVar("dd_blkverify_class").GetString();
			class<Actor> c = n;
			if (!c) { Console.Printf("BLKVERIFY missing class"); return; }
			mo = Actor.Spawn(c, (1400, 0, 0));
			if (!mo) { Console.Printf("BLKVERIFY spawn failed"); return; }
			spawned = true;
			mo.angle = 180;
			mo.target = p;
			mo.SetStateLabel("See");
			return;
		}
		if (!spawned) return;
		if (!mo) { if (level.maptime % 35 == 0) Console.Printf("BLKVERIFY t=%d gone", level.maptime); return; }
		if (level.maptime == 160) p.SetOrigin((-2850, 0, 0), false);
		String force = CVar.FindCVar("dd_blkverify_force").GetString();
		if (level.maptime == 200 && force != "") { p.SetOrigin((0, 0, 0), false); mo.SetOrigin((1400, 0, 0), false); mo.SetState(mo.FindStateByString(force)); }
		if (level.maptime == 300) p.SetOrigin((0, 0, 0), false);
		if (level.maptime == 315 && mo.health > 0) mo.DamageMobj(p, p, 1, 'None');
		if (level.maptime % 5) return;
		String st = "other";
		if (mo.health <= 0) st = "dead";
		else if (mo.InStateSequence(mo.CurState, mo.ResolveState("Missile"))) st = "missile";
		else if (mo.InStateSequence(mo.CurState, mo.ResolveState("Melee"))) st = "melee";
		else if (mo.InStateSequence(mo.CurState, mo.ResolveState("Pain"))) st = "pain";
		else if (mo.InStateSequence(mo.CurState, mo.ResolveState("See"))) st = "see";
		else if (mo.InStateSequence(mo.CurState, mo.ResolveState("Spawn"))) st = "spawn";
		Console.Printf("BLKVERIFY t=%d alpha=%.3f style=%d stealth=%d state=%s dist=%d z=%d health=%d", level.maptime,
			mo.Alpha, mo.GetRenderStyle(), mo.bStealth, st, int(mo.Distance2D(p)), int(mo.pos.z - mo.floorz), mo.health);
	}
}
'''


def map_lumps():
    t = ['namespace = "zdoom";']
    for x, y in ((-256, -512), (-256, 512), (1800, 512), (1800, -512)):
        t.append(f"vertex {{ x = {x}.0; y = {y}.0; }}")
    for i in range(4):
        t.append(f"linedef {{ v1 = {i}; v2 = {(i + 1) % 4}; sidefront = {i}; blocking = true; }}")
        t.append('sidedef { sector = 0; texturemiddle = "STONE2"; }')
    t.append('sector { heightfloor = 0; heightceiling = 256; texturefloor = "FLAT5"; textureceiling = "CEIL3_5"; lightlevel = 224; }')
    for x, y in ((-3000, -150), (-3000, 150), (-2700, 150), (-2700, -150)):   # the sealed closet
        t.append(f"vertex {{ x = {x}.0; y = {y}.0; }}")
    for i in range(4):
        t.append(f"linedef {{ v1 = {4 + i}; v2 = {4 + (i + 1) % 4}; sidefront = {4 + i}; blocking = true; }}")
        t.append('sidedef { sector = 1; texturemiddle = "STONE2"; }')
    t.append('sector { heightfloor = 0; heightceiling = 128; texturefloor = "FLAT5"; textureceiling = "CEIL3_5"; lightlevel = 160; }')
    t.append("thing { x = 0.0; y = 0.0; angle = 0; type = 1; skill1 = true; skill2 = true; skill3 = true; "
             "skill4 = true; skill5 = true; single = true; }")
    return [("MAP01", b""), ("TEXTMAP", "\n".join(t).encode()), ("ENDMAP", b"")]


def blocked_invisible():
    out = []
    for line in open(REPO / "mods" / "doomerfall" / "src" / "doomerfall_encounters.txt", encoding="utf-8"):
        s = line.split('#')[0].split()
        if len(s) >= 3 and s[0] == 'block' and s[2] == 'invisible':
            out.append(s[1])
    return out


def launch(a, work, cls):
    name = f"blk-{cls}"
    log = work / f"log-{name}.txt"   # this build names +logfile <name> as log-<name>.txt in the working folder
    log.unlink(missing_ok=True)
    files = [os.path.join(a.mods, CH)] + [os.path.join(a.mods, n) for n in DRLA] + [a.chcompat,
             str(REPO / "mods" / "doomerfall" / "src"), str(work / "blkverify.wad")]
    args = [a.exe, "-iwad", os.path.join(a.wads, "DOOM2.WAD"), "-file", *files, "-noautoload",
            "-config", str(work / f"{name}.ini"), "-skill", "3", "+logfile", name, "+vid_fullscreen", "0",
            "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
            "+set", "dd_blkverify_class", cls, "+set", "dd_blkverify_force", a.force, "-ddtestquit", "455", "+map", "MAP01"]
    code = subprocess.call([sys.executable, QUIET, "--timeout", "60", "--cwd", str(work), "--", *args],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    return cls, code, body


def seen(alpha, style, stealth):
    if style == 0:
        return 0.0
    if stealth or style not in (1, 2, 4):
        return alpha
    return 1.0


def judge(rows):
    vis = [seen(r['alpha'], r['style'], r['stealth']) for r in rows if r['state'] != 'dead']
    if not vis:
        return 'no samples', vis
    low = [v < 0.35 for v in vis]
    run = best = 0
    for b in low:
        run = run + 1 if b else 0
        best = max(best, run)
    if best >= 7 or sum(low) >= len(low) / 4:
        return 'vanishes', vis
    return ('dims briefly' if any(low) else 'never vanishes'), vis


def summarize(cls, body):
    rows = []
    for m in re.finditer(r"BLKVERIFY t=(\d+) alpha=([\d.]+) style=(\d+) stealth=(\d) state=(\w+) dist=(\d+) z=(-?\d+) health=(-?\d+)", body):
        rows.append(dict(t=int(m.group(1)), alpha=float(m.group(2)), style=int(m.group(3)), stealth=int(m.group(4)),
                         state=m.group(5), dist=int(m.group(6)), z=int(m.group(7)), health=int(m.group(8))))
    verdict, vis = judge(rows)
    live = [r for r in rows if r['state'] != 'dead']
    def frac(states):
        sub = [seen(r['alpha'], r['style'], r['stealth']) for r in live if r['state'] in states]
        return f"{sum(v < 0.35 for v in sub)}/{len(sub)}" if sub else "-"
    def fract(pick):
        sub = [seen(r['alpha'], r['style'], r['stealth']) for r in live if pick(r)]
        return f"{sum(v < 0.35 for v in sub)}/{len(sub)}" if sub else "-"
    styles = sorted({STYLE.get(r['style'], str(r['style'])) for r in live})
    return dict(cls=cls, verdict=verdict, n=len(live), min=min(vis) if vis else None, max=max(vis) if vis else None,
                low=f"{sum(v < 0.35 for v in vis)}/{len(vis)}", moving=frac(('see',)), attacking=frac(('missile', 'melee')),
                pain=frac(('pain',)), other=frac(('other', 'spawn')),
                away=fract(lambda r: 160 < r['t'] <= 300), back=fract(lambda r: 300 < r['t'] <= 370), styles=','.join(styles), stealth=any(r['stealth'] for r in live),
                mindist=min((r['dist'] for r in live), default=None), fatal=FATAL.findall(body)[:2],
                missing='spawn failed' in body or 'missing class' in body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("work")
    ap.add_argument("--mods", default=r"D:\dev\DoomDaggerfall\GameMods")
    ap.add_argument("--wads", default=r"D:\dev\DoomDaggerfall\GameResources\wads")
    ap.add_argument("--chcompat", default=r"D:\dev\DoomDaggerfall-build\ch-compat.pk3")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--force", default="", help="state label to put the monster in at tic 200 (player back in the room, "
                    "monster moved 1400 away): checks a cloak state the class enters only by chance")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    cvarinfo = b'server string dd_blkverify_class = "";\nserver string dd_blkverify_force = "";\n'
    mapinfo = b'gameinfo { AddEventHandlers = "DDBlockedVerify" }\n'
    md.write_wad(work / "blkverify.wad", [("MAPINFO", mapinfo), ("CVARINFO", cvarinfo), ("ZSCRIPT", ZSCRIPT.encode())] + map_lumps())
    targets = blocked_invisible()
    classes = targets + CONTROLS
    if a.only:
        classes = [c for c in classes if c in a.only.split(',')]
    with ThreadPoolExecutor(a.jobs) as ex:
        results = list(ex.map(lambda c: launch(a, work, c), classes))
    out = ["| Class | Role | Verdict | Samples | Seen min / max | Samples below 0.35: all / see (moving) / missile+melee / pain / other states (custom attacks) | while unseen / first 2 s back | "
           "Styles | STEALTH | Closest |", "|---|---|---|---|---|---|---|---|---|---|"]
    bad = 0
    for cls, code, body in results:
        s = summarize(cls, body)
        role = 'blocked invisible' if cls in targets else 'control'
        if s['fatal'] or s['missing'] or not s['n']:
            bad += 1
        mm = f"{s['min']:.2f} / {s['max']:.2f}" if s['min'] is not None else "-"
        out.append(f"| {cls} | {role} | {s['verdict']}{' (fatal ' + str(s['fatal']) + ')' if s['fatal'] else ''}"
                   f"{' (not spawned)' if s['missing'] else ''} | {s['n']} | {mm} | {s['low']} / {s['moving']} / "
                   f"{s['attacking']} / {s['pain']} / {s['other']} | {s['away']} / {s['back']} | {s['styles']} | {'yes' if s['stealth'] else 'no'} | {s['mindist']} |")
        print(out[-1])
    (work / "verify.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {work / 'verify.md'}; {bad} runs without usable samples")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
