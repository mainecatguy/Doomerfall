"""Card ammotypes/02: Steel Slugs, Dwemer Centurion Slugs, Fine Buckshot, Adamantium Penetrators and Ebony Sand.

Runs DRLA and the Doomerfall mod without Daggerfall, on a test map of one big empty room (built here), with each
shell loaded through the test hook (+set dd_ammoshot_test "load 1 <tier>"). Without Daggerfall there is no damage
bonus, so a shell's effect must give exactly the gun's own blast (its pellets as Doom would have rolled them, logged as
"blast"); Daggerfall's bonus (DoomerfallAmmoTiers.cs, Own) then makes the total, and is checked in the source.

1. Barrels and totals: a Shotgun, a Double Shotgun firing both barrels and one barrel, a Quad Shotgun and an Assault
   Shotgun (one-pellet calls) fire 2 shots each into a big target 48 units away. Every bullet must hit, the bullets per
   pull must follow the shell's rule, and the damage on the target must equal the blast.
2. Ebony Sand's distance table: a Shotgun fires into the target at 100 to 1200 units.
3. Ebony Sand from the largest shotgun at Shotguns 100 into a crowd of 40 imps: the time the player's tic takes (the
   shot is fired in it) and the longest gap between tics, against the same with Regular Shells.

usage: python quiet_run.py --timeout 900 -- python tools/ammotypes/shells_test.py <uzdoom.exe> <work folder>
"""
import re, struct, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
MOD = REPO / "mods" / "doomerfall" / "src"
BAD = re.compile(r'Script error, "(barrels|falloff|crowd|src|uzdoom)|(barrels|falloff|crowd\d|uzdoom)\.pk3:zscript\S*, line \d+|src[/\\]zscript\S*, line \d+|\bFatal error|VM execution aborted|Tried to read from address zero', re.I)

TEXTMAP = """namespace = "zdoom";
thing { x = 0.0; y = 0.0; angle = 0; type = 1; skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; }
vertex { x = -4096.0; y = -4096.0; }
vertex { x = 4096.0; y = -4096.0; }
vertex { x = 4096.0; y = 4096.0; }
vertex { x = -4096.0; y = 4096.0; }
linedef { v1 = 0; v2 = 3; sidefront = 0; blocking = true; }
linedef { v1 = 3; v2 = 2; sidefront = 1; blocking = true; }
linedef { v1 = 2; v2 = 1; sidefront = 2; blocking = true; }
linedef { v1 = 1; v2 = 0; sidefront = 3; blocking = true; }
sidedef { sector = 0; texturemiddle = "STARTAN2"; }
sidedef { sector = 0; texturemiddle = "STARTAN2"; }
sidedef { sector = 0; texturemiddle = "STARTAN2"; }
sidedef { sector = 0; texturemiddle = "STARTAN2"; }
sector { heightfloor = 0; heightceiling = 2048; texturefloor = "FLOOR4_8"; textureceiling = "CEIL3_5"; lightlevel = 200; }
"""

HARNESS = """version "4.10"
class ShellTest : EventHandler
{
	const MODE = %MODE%; // 0 barrels and totals, 1 sand distance, 2 crowd
	const HIGH = 1000;   // modes 0 and 1: the player floats this high, so no grain hits the floor
	int job, shots, fireTic, refillTic, shotNo;
	Actor target;
	double tickStart, lastTick;
	bool started;

	// Each job: a gun, the shells in its magazine before each shot (0: as many as it holds, at most 8), and how far the
	// target's front is.
	static const String Gun[] = { %GUNS% };
	static const int Clip[] = { %CLIPS% };
	static const int Face[] = { %FACES% };
	const SHOTCOUNT = %SHOTS%;

	override void WorldThingDamaged(WorldEvent e)
	{
		if (fireTic > 0 && (e.Thing == target || MODE == 2 && e.Thing.bIsMonster))
			Console.Printf("SHELLTEST damage %d %d", shotNo, e.Damage);
	}

	override void WorldTick()
	{
		tickStart = MSTimeF();
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 10) return;
		if (!started)
		{
			started = true;
			p.cheats |= CF_GODMODE; // the crowd's imps fight back
			%SETUP%
			let t = new("ShellTimer"); t.h = self; t.ChangeStatNum(Thinker.STAT_USER_MAX);
			if (MODE == 2)
				for (int i = 0; i < 40; i++)
				{
					let imp = Actor.Spawn("DoomImp", (180 + 12 * i, (i % 8 - 3.5) * 40, 0), ALLOW_REPLACE);
					if (imp) { imp.bNoGravity = false; imp.health = 100000; imp.angle = 180; }
				}
		}
		if (MODE != 2) { mo.bNoGravity = true; mo.SetZ(HIGH); mo.vel = (0, 0, 0); }
		if (job >= Gun.Size()) return;
		p.attackdown = false;
		if (shots == 0 && fireTic == 0)
		{
			class<Weapon> k = Gun[job];
			if (!k) { Console.Printf("SHELLTEST nogun %s", Gun[job]); job++; return; }
			mo.GiveInventory(k, 1); mo.GiveInventory("Shell", 200);
			p.PendingWeapon = Weapon(mo.FindInventory(k));
			if (target) target.Destroy();
			if (MODE != 2) target = Actor.Spawn("ShellTarget", (Face[job] + 128, 0, HIGH + 41 - 256), NO_REPLACE);
			fireTic = -1; refillTic = 0;
			Console.Printf("SHELLTEST job %d %s clip %d face %d", job, Gun[job], Clip[job], Face[job]);
		}
		if (shots >= SHOTCOUNT)
		{
			if (level.maptime - fireTic > 45) { job++; shots = 0; fireTic = 0; if (job == Gun.Size()) Console.Printf("SHELLTEST done"); }
			return;
		}
		if (!((p.WeaponState & WF_WEAPONREADY) && p.PendingWeapon == WP_NOCHANGE && p.ReadyWeapon && level.maptime - fireTic > 30))
			return;
		let w = p.ReadyWeapon;
		if (refillTic == 0)
		{
			// The magazine is filled a few tics before the shot, so the shot's own shells are what it loses.
			if (w.AmmoType1)
			{
				let m = mo.FindInventory(w.AmmoType1);
				if (!m) { mo.GiveInventory(w.AmmoType1, 1); m = mo.FindInventory(w.AmmoType1); }
				if (m) m.Amount = Clip[job] > 0 ? Clip[job] : max(m.Amount, min(8, m.MaxAmount));
			}
			refillTic = level.maptime;
			return;
		}
		if (level.maptime - refillTic < 3) return;
		refillTic = 0;
		if (MODE == 2) mo.angle = 0; else mo.angle = mo.AngleTo(target);
		mo.pitch = 0;
		shots++; shotNo++; fireTic = level.maptime;
		Console.Printf("SHELLTEST fire %d %s tic %d", shotNo, w.GetClassName(), level.maptime);
		mo.FireWeapon(null);
	}
}

// Runs after the player and the items on it (which fire the held shells), before the monsters.
class ShellTimer : Thinker
{
	ShellTest h;
	override void Tick()
	{
		double now = MSTimeF();
		if (h && h.fireTic > 0 && level.maptime - h.fireTic < 25)
			Console.Printf("SHELLTEST time %d player %.3f gap %.3f", level.maptime - h.fireTic, now - h.tickStart, h.lastTick > 0 ? h.tickStart - h.lastTick : 0);
		if (h) h.lastTick = h.tickStart;
	}
}

// A big target that only takes hits.
class ShellTarget : Actor
{
	Default { Health 100000000; Radius 128; Height 512; Mass 100000; +SHOOTABLE +SOLID +NODAMAGETHRUST +NOGRAVITY +DONTTHRUST }
	States { Spawn: TROO A -1; Stop; }
}
"""

SKILL100 = """let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
			r.testRules = true;
			r.testRule[DoomerfallRules.ShotPelletBp] = 10000;
			mo.GiveInventory("DoomerfallShotgunsPerks", 1);"""

SHELLS = {1: "Steel Slugs", 3: "Fine Buckshot", 4: "Centurion Slugs", 5: "Adamantium Penetrators", 8: "Ebony Sand"}
BONUS = {1: 0.20, 3: 0.30, 4: 0.35, 5: 0.20, 8: 3.00}


def wad_lump(name, data):
    return name.encode().ljust(8, b"\0"), data


def map_wad():
    lumps = [wad_lump("DDSHELL", b""), wad_lump("TEXTMAP", TEXTMAP.encode()), wad_lump("ENDMAP", b"")]
    body, dirs, ofs = b"", b"", 12
    for name, data in lumps:
        dirs += struct.pack("<ii", ofs + len(body), len(data)) + name
        body += data
    return b"PWAD" + struct.pack("<ii", len(lumps), 12 + len(body)) + body + dirs


def harness(work, name, mode, guns, clips, faces, shots, skill=False):
    path = work / f"{name}.pk3"
    text = (HARNESS.replace("%MODE%", str(mode)).replace("%GUNS%", ", ".join(f'"{g}"' for g in guns))
            .replace("%CLIPS%", ", ".join(map(str, clips))).replace("%FACES%", ", ".join(map(str, faces)))
            .replace("%SHOTS%", str(shots)).replace("%SETUP%", SKILL100 if skill else ""))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "ShellTest" }\nmap DDSHELL "Shell test" { }\n')
        z.writestr("maps/DDSHELL.wad", map_wad())
    return path


def run(exe, pk3, work, name, load, timeout=200):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *[str(MODS / n) for n in DRLA], str(MOD), str(pk3),
            "-config", str(work / f"{name}.ini"), "-nosound", "-noautoload", "-noactivate", "-stdout", "-rngseed", "777",
            "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
            "+vid_fullscreen", "0", "-width", "640", "-height", "400", "-skill", "3",
            "+set", "dd_ruletest", "1", "+set", "dd_ammoshot_test", f"load 1 {load}", "+map", "DDSHELL"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                time.sleep(0.3)
                text = out.read_text(errors="replace")
                if "SHELLTEST done" in text or BAD.search(text):
                    time.sleep(0.5)
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def parse(lines):
    """[{no, gun, pulls: [dict], damage: [int], times: [(tic, player ms, gap ms)]}]"""
    shots, cur = [], None
    for l in lines:
        m = re.search(r"SHELLTEST fire (\d+) (\S+)", l)
        if m:
            cur = {"no": int(m[1]), "gun": m[2], "pulls": [], "damage": [], "times": []}
            shots.append(cur)
            continue
        if not cur:
            continue
        m = re.search(r"SHELLPULL (\S+) (\S+) layer (-?\d+) barrels (\d+) pellets (\d+) blast (\d+) -> (\d+) bullets, (\d+) damage, "
                      r"spread (\S+) x (\S+) \(gun (\S+) x (\S+)\)", l)
        if m:
            cur["pulls"].append(dict(gun=m[1], effect=m[2], barrels=int(m[4]), pellets=int(m[5]), blast=int(m[6]), n=int(m[7]),
                                     dealt=int(m[8]), sx=float(m[9]), sz=float(m[10]), gx=float(m[11]), gz=float(m[12])))
        m = re.search(r"SHELLTEST damage (\d+) (\d+)", l)
        if m and int(m[1]) == cur["no"]:
            cur["damage"].append(int(m[2]))
        m = re.search(r"SHELLTEST time (\d+) player (\S+) gap (\S+)", l)
        if m:
            cur["times"].append((int(m[1]), float(m[2]), float(m[3])))
    return shots


def expected_n(tier, pellets, barrels):
    return {1: barrels, 4: 2 * barrels, 3: 2 * pellets, 5: max(barrels, (pellets + 1) // 2),
            8: min(max(10 * pellets, barrels), max(barrels, 120))}[tier]


def expected_spread(tier, s):
    if tier == 1: return max(s - 5, 0.25 * s)
    if tier == 4: return max(s - 4, 0.35 * s)
    if tier == 3: return s
    if tier == 5: return max(s - 2, 0.6 * s)
    return max(1.0, s + min(s, 4.5))


def falloff(d):
    pts = [(180, 1), (360, 0.75), (540, 0.5), (720, 0.33), (1080, 0)]
    if d <= 180: return 1
    for (a, fa), (b, fb) in zip(pts, pts[1:]):
        if d <= b: return fa + (fb - fa) * (d - a) / (b - a)
    return 0


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    fails = 0

    def check(ok, what):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}")

    # Daggerfall's totals, from the source.
    cs = (REPO / "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallAmmoTiers.cs").read_text()
    for tier, b in BONUS.items():
        check(re.search(r"new double\[\] \{ Shells, %d, %.2f \}" % (tier, b), cs) is not None,
              f"Daggerfall: {SHELLS[tier]} total {100 + b * 100:.0f}% (shells tier {tier} bonus {b:+.2f})")

    # 1. Barrels and totals.
    guns = ["RLShotgun", "RLDoubleShotgun", "RLDoubleShotgun", "RLQuadShotgun", "RLAssaultShotgun"]
    barrels = [1, 2, 1, 4, 1]
    pk = harness(work, "barrels", 0, guns, [0, 2, 1, 0, 0], [48] * 5, 2)
    for tier in [0] + list(SHELLS):
        name = SHELLS.get(tier, "Regular")
        lines = run(exe, pk, work, f"barrels-{tier}", tier)
        bad = [l for l in lines if BAD.search(l)]
        check(not bad and any("SHELLTEST done" in l for l in lines), f"{name}: ran {bad[:2]}")
        shots = parse(lines)
        check(len(shots) == 2 * len(guns), f"{name}: {len(shots)} shots fired")
        for i, s in enumerate(shots):
            job = i // 2
            pulls = s["pulls"]
            if tier == 0:
                check(not pulls and s["damage"], f"  {name} {guns[job]}: fires as it is ({len(s['damage'])} hits, {sum(s['damage'])} damage)")
                continue
            if len(pulls) != 1:
                check(False, f"  {name} {guns[job]} shot {s['no']}: {len(pulls)} pulls logged")
                continue
            p = pulls[0]
            n = expected_n(tier, p["pellets"], barrels[job])
            # The Quad Shotgun's 4 close impact hits of 150 (DRLA's RLQuadImpactPuff, range 128) are not pellets and fire
            # as they are; they land on the target too.
            if guns[job] == "RLQuadShotgun":
                impact = [d for d in s["damage"] if d == 150]
                check(len(impact) >= 4, f"  {name} {guns[job]}: its 4 impact hits of 150 fire as they are")
                for d in impact[:4]:
                    s["damage"].remove(d)
            hits = len(s["damage"])
            line = (f"  {name} {guns[job]}{' one barrel' if job == 2 else ''}: barrels {p['barrels']}, pellets {p['pellets']} -> "
                    f"{p['n']} bullets, blast {p['blast']}, on the target {sum(s['damage'])} in {hits} hits, "
                    f"spread {p['sx']:.2f} x {p['sz']:.2f} from {p['gx']:.2f} x {p['gz']:.2f}")
            ok = p["barrels"] == barrels[job] and p["n"] == n and p["dealt"] == p["blast"] and sum(s["damage"]) == p["blast"]
            ok &= abs(p["sx"] - expected_spread(tier, p["gx"])) < 0.002 and abs(p["sz"] - expected_spread(tier, p["gz"])) < 0.002
            if tier != 8:
                ok &= hits == n
            check(ok, line)

    # 2. Ebony Sand over distance (front of the target; a grain off the centre line goes up to 2% further).
    faces = [100, 300, 450, 600, 900, 1200]
    pk = harness(work, "falloff", 1, ["RLShotgun"] * len(faces), [0] * len(faces), faces, 2)
    lines = run(exe, pk, work, "falloff-8", 8)
    bad = [l for l in lines if BAD.search(l)]
    check(not bad and any("SHELLTEST done" in l for l in lines), f"Ebony Sand distance: ran {bad[:2]}")
    shots = parse(lines)
    for i, s in enumerate(shots):
        d = faces[i // 2]
        if not s["pulls"]:
            check(False, f"  sand at {d}: no pull logged")
            continue
        p = s["pulls"][0]
        got, want = sum(s["damage"]), p["blast"] * falloff(d)
        check(abs(got - want) <= 0.05 * p["blast"] + 2,
              f"  sand at {d} units ({d / 30:.1f} m): {got} of a blast of {p['blast']} = {got / max(1, p['blast']):.3f}, table {falloff(d):.3f}")

    # 3. The crowd.
    times = {}
    for tier in (0, 8):
        name = SHELLS.get(tier, "Regular")
        big = "RLSteelBeast"
        pk = harness(work, f"crowd{tier}", 2, [big, "RLQuadShotgun"], [0, 0], [0, 0], 3, skill=True)
        lines = run(exe, pk, work, f"crowd-{tier}", tier, timeout=300)
        bad = [l for l in lines if BAD.search(l)]
        check(not bad and any("SHELLTEST done" in l for l in lines), f"crowd {name}: ran {bad[:2]}")
        for s in parse(lines):
            fire = [t for t in s["times"] if t[0] == 0]
            gaps = [t[2] for t in s["times"] if t[0] > 0]
            p = s["pulls"][0] if s["pulls"] else None
            what = f"{p['pellets']} pellets -> {p['n']} hits" if p else "no pull"
            print(f"    crowd {name} {s['gun']} ({what}): firing tic player+items {fire[0][1] if fire else -1:.2f} ms, "
                  f"longest gap between the next 24 tics {max(gaps) if gaps else -1:.1f} ms, monster hits {len(s['damage'])}")
            times.setdefault(name, []).append((fire[0][1] if fire else 99, max(gaps) if gaps else 99))
    if "Ebony Sand" in times and "Regular" in times:
        worst = max(t[0] for t in times["Ebony Sand"])
        gap = max(t[1] for t in times["Ebony Sand"])
        check(gap < 2 * 1000 / 35, f"crowd: no frame drop with sand (longest gap between tics {gap:.1f} ms, under two tics); "
                                   f"its firing tic took at most {worst:.2f} ms of the player's and items' time")
    print(f"RESULT {'FAIL' if fails else 'PASS'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
