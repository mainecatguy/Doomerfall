"""Card ammotypes/01: the shot hook (StateProvider.DD_Shot, Inventory.ModifyShot) and its test ammo.

1. Unchanged: DOOM.WAD E1M1, stock and with play_drlax.bat's DRLA set, no Doomerfall mod and no bridge. The player
   fires a pistol (an accurate first bullet, A_FireBullets n1 under DRLA), a shotgun (a spread shot) and a plasma rifle
   (projectiles, A_FireProjectile through A_FireCustomMissile) with a fixed -rngseed, in the engine under test and in the
   same engine with HEAD's stateprovider.zs and inventory.zs put back. Every puff and projectile must land or spawn in
   the same place, and an imp in front takes the same damage.
2. The test ammo: the same E1M1 with DRLA and the Doomerfall mod, +set dd_ammoshot_test, and the Shotguns skill's
   extra pellets at +100% (dd_ruletest). The DRLA shotgun's 7 pellets become 14 with the skill, then the test ammo
   halves them to 7 and sets their damage and spread; the pistol's accurate bullet stays one bullet but gets a spread.
   The puffs per shot, the damage each pellet does to the imp, and the logged shot are checked.

usage: python quiet_run.py --timeout 400 -- python tools/ammotypes/shot_test.py <uzdoom.exe> <work folder>
"""
import re, shutil, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
MOD = REPO / "mods" / "doomerfall" / "src"
CHANGED = ["zscript/actors/inventory/stateprovider.zs", "zscript/actors/inventory/inventory.zs", "zscript/actors/player/player.zs",
           "zscript/actors/doom/weaponpistol.zs", "zscript/actors/doom/weaponshotgun.zs", "zscript/actors/doom/weaponssg.zs"]
BAD = re.compile(r'Script error, "(e1ammo|uzdoom|src)|(e1ammo|uzdoom)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)

HARNESS = """version "4.10"
class E1Ammo : EventHandler
{
	int step, shots, fireTic, shotNo;
	Actor imp;
	const MODE = %MODE%; // 0 unchanged check, 1 test ammo
	override void WorldThingSpawned(WorldEvent e)
	{
		let a = e.Thing;
		if (!a || fireTic <= 0) return;
		String n = a.GetClassName();
		if (n == "BulletPuff" || n == "RLBulletPuff" || a.bMissile && a.target && a.target.player)
			Console.Printf("E1AMMO spawn %d %s %.3f %.3f %.3f", shotNo, n, a.pos.X, a.pos.Y, a.pos.Z);
	}
	override void WorldThingDamaged(WorldEvent e)
	{
		if (e.Thing == imp) Console.Printf("E1AMMO damage %d %d", shotNo, e.Damage);
	}
	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 15) return;
		if (level.maptime == 15)
		{
			%SETUP%
			imp = Actor.Spawn("E1Target", mo.Vec3Angle(160, mo.angle), NO_REPLACE);
		}
		static const String Guns[] = { "RLPistol", "RLShotgun", "RLPlasmaRifle", "E1AccurateGun" };
		static const String Stock[] = { "Pistol", "Shotgun", "PlasmaRifle", "E1AccurateGun" };
		static const String Ammo[] = { "Clip", "Shell", "Cell", "Clip" };
		p.attackdown = false;
		if (level.maptime == 16) Console.Printf("E1AMMO imp %s at %.0f %.0f %.0f, player %.0f %.0f %.0f", imp ? "yes" : "no", imp ? imp.pos.X : 0, imp ? imp.pos.Y : 0, imp ? imp.pos.Z : 0, mo.pos.X, mo.pos.Y, mo.pos.Z);
		if (step >= 4) return;
		if (shots == 0 && fireTic == 0)
		{
			class<Weapon> k = Guns[step];
			if (!k) k = Stock[step];
			mo.GiveInventory(k, 1); mo.GiveInventory(Ammo[step], 100);
			p.PendingWeapon = Weapon(mo.FindInventory(k));
			fireTic = -1;
		}
		if (shots >= 3)
		{
			if (level.maptime - fireTic > 40) { step++; shots = 0; fireTic = 0; if (step == 4) Console.Printf("E1AMMO done"); }
			return;
		}
		if ((p.WeaponState & WF_WEAPONREADY) && p.PendingWeapon == WP_NOCHANGE && p.ReadyWeapon && level.maptime - fireTic > 25)
		{
			let w = p.ReadyWeapon;
			if (w.AmmoType1) { let m = mo.FindInventory(w.AmmoType1); if (!m) { mo.GiveInventory(w.AmmoType1, 1); m = mo.FindInventory(w.AmmoType1); } if (m) m.Amount = max(m.Amount, min(8, m.MaxAmount)); }
			mo.angle = mo.AngleTo(imp); mo.pitch = 0;
			shots++; shotNo++; fireTic = level.maptime;
			Console.Printf("E1AMMO fire %d %s", shotNo, w.GetClassName());
			mo.FireWeapon(null);
		}
	}
}

// A target that only takes hits: not a monster, so -nomonsters keeps it, and it bleeds, so a hit draws no puff.
class E1Target : Actor
{
	Default { Health 1000000; Radius 24; Height 56; Mass 100000; +SHOOTABLE +SOLID +NODAMAGETHRUST }
	States { Spawn: TROO A -1; Stop; }
}

// A gun whose every shot is A_FireBullets' accurate single bullet (a first shot with no refire).
class E1AccurateGun : Pistol
{
	States
	{
	Fire:
		PISG B 6 A_FireBullets(5.6, 0, 1, 5, "BulletPuff");
		PISG C 4;
		Goto Ready;
	}
}
"""

# Mode 1 only (the Doomerfall mod is loaded): the Shotguns skill's +100% pellets without a Daggerfall character.
SETUP = """let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
			r.testRules = true;
			r.testRule[DoomerfallRules.ShotPelletBp] = 10000;
			mo.GiveInventory("DoomerfallShotgunsPerks", 1);"""


def run(exe, files, work, name, extra=()):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "-rngseed", "777", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320",
            "-height", "200", "-skill", "3", *extra, "+map", "E1M1"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 150
        try:
            while p.poll() is None and time.monotonic() < deadline:
                time.sleep(0.2)
                text = out.read_text(errors="replace")
                if "E1AMMO done" in text or BAD.search(text):
                    time.sleep(0.5)
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def harness(work, mode):
    path = work / f"e1ammo{mode}.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", HARNESS.replace("%MODE%", str(mode)).replace("%SETUP%", SETUP if mode == 1 else ""))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "E1Ammo" }\n')
    return path


def old_engine(exe, work):
    """A copy of the engine with the changed scripts as they were before the change (8dff09bc) in its uzdoom.pk3."""
    olddir = work / "old-engine"
    olddir.mkdir(exist_ok=True)
    for f in exe.parent.iterdir():
        if f.is_file() and f.name != "uzdoom.pk3":
            shutil.copy2(f, olddir / f.name)
    with zipfile.ZipFile(exe.parent / "uzdoom.pk3") as src, zipfile.ZipFile(olddir / "uzdoom.pk3", "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename in CHANGED:
                data = subprocess.run(["git", "show", "8dff09bc:UZDoom/wadsrc/static/" + item.filename], cwd=REPO,
                                      capture_output=True, check=True).stdout
            dst.writestr(item, data)
    return olddir / exe.name


def shots(lines):
    """{shot number: (gun, [spawns], [damages])}"""
    got = {}
    for l in lines:
        m = re.match(r"E1AMMO fire (\d+) (\S+)", l)
        if m:
            got[int(m[1])] = (m[2], [], [])
        m = re.match(r"E1AMMO spawn (\d+) (.*)", l)
        if m and int(m[1]) in got:
            got[int(m[1])][1].append(m[2])
        m = re.match(r"E1AMMO damage (\d+) (\d+)", l)
        if m and int(m[1]) in got:
            got[int(m[1])][2].append(int(m[2]))
    return got


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    fails = 0

    def check(ok, what):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}")

    # 1. Unchanged without Daggerfall.
    old = old_engine(exe, work)
    h0 = harness(work, 0)
    for setname, files in (("stock", [h0]), ("drla", [MODS / n for n in DRLA] + [h0])):
        got = {}
        for which, e in (("new", exe), ("old", old)):
            lines = run(e, files, work, f"{setname}-{which}")
            bad = [l for l in lines if BAD.search(l)]
            got[which] = shots(lines)
            n = sum(len(s[1]) for s in got[which].values())
            check(not bad and any("E1AMMO done" in l for l in lines) and n > 0,
                  f"{setname} {which}: E1M1 ran, {len(got[which])} shots, {n} puffs and projectiles {bad[:2]}")
        check(got["new"] == got["old"], f"{setname}: every puff, projectile and damage the same with and without the change")

    # 2. The test ammo with the Shotguns skill's extra pellets.
    h1 = harness(work, 1)
    lines = run(exe, [MODS / n for n in DRLA] + [MOD, h1], work, "testammo",
                ["+set", "dd_ruletest", "1", "+set", "dd_ammoshot_test", "x0.5 =7 +1 =2"])
    bad = [l for l in lines if BAD.search(l)]
    check(not bad and any("E1AMMO done" in l for l in lines), f"test ammo: E1M1 ran {bad[:2]}")
    logged = [l for l in lines if "AMMOSHOT" in l]
    for l in logged[:12]:
        print("   ", l.strip())
    got = shots(lines)
    for no, (gun, spawns, dmg) in sorted(got.items()):
        puffs = [s for s in spawns if "Puff" in s]
        print(f"    shot {no} {gun}: {len(puffs)} puffs, {len(spawns) - len(puffs)} projectiles, damage {dmg}")
    sg = [v for v in got.values() if v[0] == "RLShotgun"]
    ps = [v for v in got.values() if v[0] == "RLPistol"]
    sgLog = [l for l in logged if "RLShotgun kind 1" in l]
    check(sgLog and all("gun pellets 7 " in l and "skill pellets 14 " in l and "ammo pellets 7 damage 7.00" in l for l in sgLog),
          "shotgun: the gun's 7 pellets, 14 with the skill, 7 after the test ammo, at 7 damage")
    # A pellet that hits the imp draws blood, not a puff: puffs and hits on the imp add up to the pellets.
    check(sg and all(len([s for s in v[1] if "Puff" in s]) + len(v[2]) == 7 for v in sg), "shotgun: 7 pellets a shot (puffs + hits)")
    check(sg and all(d in (7, 14, 21) for v in sg for d in v[2]) and any(v[2] for v in sg),
          "shotgun: every pellet on the imp does 7 x Doom's 1-3 roll")
    check(sgLog and all(re.search(r"\| ammo pellets 7 damage 7\.00 spread (\S+) x 2\.000", l) for l in sgLog),
          "shotgun: spread height set to 2 degrees")
    pLog = [l for l in logged if "RLPistol kind 1" in l]
    check(pLog and all("spread 4.000 x 0.000 | ammo pellets 1 damage 7.00 spread 5.000 x 2.000" in l for l in pLog),
          "DRLA pistol (a spread shot of 1): its 4 degrees widened by 1, height set to 2")
    check(ps and all(len([s for s in v[1] if "Puff" in s]) + len(v[2]) == 1 for v in ps), "pistol: 1 bullet a shot")
    aLog = [l for l in logged if "E1AccurateGun kind 0" in l]
    check(aLog and all("gun pellets 1 damage 5.00 spread 5.600 x 0.000 | skill pellets 1 damage 5.00 spread 0.000 x 0.000 | ammo pellets 1 damage 7.00 spread 1.000 x 2.000" in l for l in aLog),
          "accurate bullet: starts with no spread, gets the test ammo's 1 degree wide and 2 high")
    plLog = [l for l in logged if "RLPlasmaRifle kind 3" in l]
    check(bool(plLog), "plasma rifle: its projectile shots reach the hook")
    print(f"RESULT {'FAIL' if fails else 'PASS'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
