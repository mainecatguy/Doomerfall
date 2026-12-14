"""Card ammotypes/04: ammo that pierces, bleeds, burns and fragments (DoomerfallAmmoHits.zs).

DRLA + the Doomerfall mod on DOOM.WAD E1M1, no Daggerfall. The harness loads each ammo as Daggerfall would
(DoomerfallAmmoTiers.loadedType/loadedTier) and stands in for Daggerfall's damage bonus with a hit part that multiplies
the gun's own hits by the ammo's bonus (DoomerfallAmmoTiers.cs Own: the hit). Four big targets stand in a line in front
of the player, 96 units apart (A first). One shot per case; damage is then watched for 4 seconds (burn and bleed).

  test pistol  one bullet of 100, no roll           test shotgun  7 pellets of 10, no roll, nearly no spread
  bolt rifle   DoomerfallBoltActionRifle (a Rifles gun, rolled damage)

Then the skills: Pistols 100 with Dwemer (6 fragments, not 3) and Rifles 50 with Adamantium (2 more enemies, not 1),
through the rules' test set (+set dd_ruletest 1).

usage: python quiet_run.py --timeout 600 -- python tools/ammotypes/effects_test.py <uzdoom.exe> <work folder>
"""
import re, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "ammotypes"))
import shot_test  # noqa: E402

IWAD, MODS, DRLA, MOD = shot_test.IWAD, shot_test.MODS, shot_test.DRLA, shot_test.MOD
BAD = re.compile(r'Script error, "(e4fx|uzdoom|src)|(e4fx|uzdoom)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)

# name, gun, ammo type, tier, Daggerfall's bonus (the hit), rules ("" none, "p100", "r50")
CASES = [
    ("Regular bullets", "E4Gun", 0, 0, 0.0, ""),
    ("Adamantium bullets", "E4Gun", 0, 5, 0.20, ""),
    ("Ebony Black Powder", "E4Gun", 0, 8, 0.0, ""),
    ("Daedric bullets", "E4Gun", 0, 9, 0.50, ""),
    ("Dwemer Frag Rounds", "E4Gun", 0, 4, 0.35, ""),
    ("Regular shells", "E4Shotgun", 1, 0, 0.0, ""),
    ("Orichalcum Razor Buckshot", "E4Shotgun", 1, 6, 0.0, ""),
    ("Daedric shells", "E4Shotgun", 1, 9, 0.50, ""),
    ("Adamantium Penetrators", "E4Shotgun", 1, 5, 0.20, ""),
    ("Dwemer + Pistols 100", "E4Gun", 0, 4, 0.35, "p100"),
    ("Regular + Rifles 50", "DoomerfallBoltActionRifle", 0, 0, 0.0, "r50"),
    ("Adamantium + Rifles 50", "DoomerfallBoltActionRifle", 0, 5, 0.20, "r50"),
]

HARNESS = """version "4.10"
class E4Fx : EventHandler
{
	int step, phaseTic, caseNo;
	bool fired;
	Array<Actor> targets;

	override void WorldThingDamaged(WorldEvent e)
	{
		static const String Names[] = { "A", "B", "C", "D" };
		int k = targets.Find(e.Thing);
		if (k >= targets.Size() || k >= 4 || caseNo <= 0) return;
		String inf = e.Inflictor ? e.Inflictor.GetClassName() : 'None';
		String type = e.DamageType;
		Console.Printf("E4 dmg %d %s %d %s %s", caseNo, Names[k], e.Damage, type, inf);
	}

	void Rules(String which)
	{
		let h = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		for (int i = 0; i < DoomerfallRules.RuleCount; i++) h.testRule[i] = 0;
		h.testRules = which != "";
		if (which == "p100") { h.testRule[DoomerfallRules.PistFragments] = 3; h.testRule[DoomerfallRules.PistFragmentBp] = 3300; h.testRule[DoomerfallRules.PistFragmentTurnCdeg] = 250; }
		if (which == "r50") h.testRule[DoomerfallRules.RiflePen] = 1;
	}

	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 15) return;
		if (level.maptime == 15)
		{
			DoomerfallAmmoShots.Get().FindEffects(); // as a bridge session does on its first tick
			mo.GiveInventory("DoomerfallAmmoShot", 1);
			mo.GiveInventory("DoomerfallPowderPause", 1);
			mo.GiveInventory("DoomerfallAmmoHitRecord", 1);
			mo.GiveInventory("E4Bonus", 1);
			mo.GiveInventory("DoomerfallDamagePool", 1); // as with a Daggerfall character: hit parts add their bonuses
			mo.GiveInventory("DoomerfallRiflesPerks", 1);
			mo.GiveInventory("E4Gun", 1);
			mo.GiveInventory("E4Shotgun", 1);
			mo.GiveInventory("DoomerfallBoltActionRifle", 1);
			mo.GiveInventory("Clip", 200);
			mo.GiveInventory("Shell", 50);
			step = 0; phaseTic = level.maptime;
			return;
		}
		static const String Guns[] = { %GUNS% };
		static const int Types[] = { %TYPES% };
		static const int Tiers[] = { %TIERS% };
		static const double Bonus[] = { %BONUS% };
		static const String Rule[] = { %RULES% };
		if (step >= Guns.Size()) { if (step == Guns.Size()) { Console.Printf("E4 done"); step++; } return; }
		let w = Weapon(mo.FindInventory(Guns[step]));
		let ready = (p.WeaponState & WF_WEAPONREADY) && p.PendingWeapon == WP_NOCHANGE && p.ReadyWeapon == w;
		mo.GiveInventory("DoomerfallBoltActionRifleClip", 5);
		if (!fired)
		{
			if (p.ReadyWeapon != w) { if (p.PendingWeapon != w) p.PendingWeapon = w; return; }
			if (!ready || level.maptime - phaseTic < 20) return;
			for (int i = 0; i < targets.Size(); i++) if (targets[i]) targets[i].Destroy();
			targets.Clear();
			for (int i = 0; i < 4; i++) targets.Push(Actor.Spawn("E4Target", mo.Vec3Angle(64 + 96 * i, mo.angle), NO_REPLACE));
			let t = DoomerfallAmmoTiers.Get();
			t.loadedType = Types[step];
			t.loadedTier = Tiers[step];
			E4Bonus(mo.FindInventory("E4Bonus")).bonus = Bonus[step];
			Rules(Rule[step]);
			caseNo = step + 1;
			mo.pitch = 0;
			Console.Printf("E4 case %d", caseNo);
			mo.FireWeapon(null);
			fired = true; phaseTic = level.maptime;
			return;
		}
		if (level.maptime - phaseTic < 150) return; // 3 s of burn or bleed, and some
		Console.Printf("E4 end %d", caseNo);
		caseNo = 0;
		fired = false; step++; phaseTic = level.maptime;
	}
}

// Stands in for Daggerfall's damage bonus: the gun's own hits only (a puff), not the further hits that already carry it.
class E4Bonus : DoomerfallHitPart
{
	double bonus;
	override void AddHit(DoomerfallDamagePool pool, int damage, Actor inflictor, Actor victim, int flags)
	{
		if (inflictor && inflictor.bIsPuff && bonus != 0) pool.AddMore(1 + bonus);
	}
}

class E4Target : Actor
{
	Default { Health 1000000; Radius 24; Height 56; Mass 100000; +SHOOTABLE +SOLID +NODAMAGETHRUST +NOGRAVITY +ISMONSTER }
	States { Spawn: TROO A -1; Stop; }
}

// One bullet of 100, no roll, straight.
class E4Gun : Pistol
{
	States
	{
	Fire:
		PISG B 6 A_FireBullets(0, 0, 1, 100, "BulletPuff", FBF_USEAMMO | FBF_NORANDOM);
		PISG C 4;
		Goto Ready;
	}
}

// Seven pellets of 10, no roll, nearly no spread.
class E4Shotgun : Shotgun
{
	States
	{
	Fire:
		SHTG A 3;
		SHTG A 7 A_FireBullets(0.3, 0.3, 7, 10, "BulletPuff", FBF_USEAMMO | FBF_NORANDOM);
		SHTG BC 5;
		Goto Ready;
	}
}
"""


def harness(work):
    path = work / "e4fx.pk3"
    sub = {"%GUNS%": ", ".join(f'"{c[1]}"' for c in CASES), "%TYPES%": ", ".join(str(c[2]) for c in CASES),
           "%TIERS%": ", ".join(str(c[3]) for c in CASES), "%BONUS%": ", ".join(str(c[4]) for c in CASES),
           "%RULES%": ", ".join(f'"{c[5]}"' for c in CASES)}
    text = HARNESS
    for k, v in sub.items():
        text = text.replace(k, v)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "E4Fx" }\n')
    return path


def run(exe, files, work, name, timeout=400):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "-rngseed", "777", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320",
            "-height", "200", "-skill", "3", "+set", "dd_ruletest", "1", "+set", "dd_perklog", "1", "+map", "E1M1"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                time.sleep(0.3)
                text = out.read_text(errors="replace")
                if "E4 done" in text or BAD.search(text):
                    time.sleep(0.5)
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    lines = run(exe, [MODS / n for n in DRLA] + [MOD, harness(work)], work, "effects")
    fails = 0

    def check(ok, what):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}", flush=True)

    bad = [l for l in lines if BAD.search(l)]
    check(not bad and any("E4 done" in l for l in lines), f"ran to the end without a script error {bad[:3]}")

    # Per case and target: the gun's own hits (a puff), further hits (no inflictor: pierce, fragments, carry), and
    # damage over time (Fire, Bleed).
    got = {}
    for l in lines:
        m = re.search(r"E4 dmg (\d+) ([ABCD]) (\d+) (\S+) (\S+)", l)
        if not m:
            continue
        kind = "dot" if m[4].lower() in ("fire", "bleed") else "hit" if m[5] != "None" else "further"
        d = got.setdefault(int(m[1]), {}).setdefault(m[2], {"hit": [], "further": [], "dot": [], "types": set()})
        d[kind].append(int(m[3]))
        if kind == "dot":
            d["types"].add(m[4].capitalize())

    def tot(case, who, kind):
        return sum(got.get(case, {}).get(who, {}).get(kind, []))

    def n(case, who, kind):
        return len(got.get(case, {}).get(who, {}).get(kind, []))

    print("    case: A hit/further/dot | B hit/further/dot | C | D")
    for i, c in enumerate(CASES, 1):
        row = " | ".join(f"{tot(i, w, 'hit')}/{tot(i, w, 'further')}({n(i, w, 'further')})/{tot(i, w, 'dot')}" for w in "ABCD")
        print(f"    {i:2} {c[0]}: {row}")

    def near(x, want, slack=2):
        return abs(x - want) <= slack

    # Bullets (test pistol, 100 a Regular hit).
    check(tot(1, "A", "hit") == 100 and tot(1, "B", "further") + tot(1, "B", "hit") == 0, "Regular bullets: 100 on A, nothing passes on")
    check(tot(2, "A", "hit") == 120 and tot(2, "B", "further") == 120 and tot(2, "C", "further") == 0 and tot(2, "A", "dot") == 0,
          "Adamantium bullets: 120 on A, full 120 on B, none on C")
    check(tot(3, "A", "hit") == 340 and tot(3, "B", "further") == 340 and tot(3, "C", "further") == 0,
          "Ebony Black Powder: 340 on A, full 340 on B, none on C")
    check(tot(4, "A", "hit") == 150 and tot(4, "B", "further") == 150 and tot(4, "C", "further") == 0
          and near(tot(4, "A", "dot"), 150) and near(tot(4, "B", "dot"), 150) and got[4]["A"]["types"] == {"Fire"},
          "Daedric bullets: 150 on A and B, each burns for 150 (Fire)")
    check(tot(5, "A", "hit") == 135 and n(5, "B", "further") == 3 and tot(5, "B", "further") == 135 and tot(5, "A", "dot") == 0,
          "Dwemer Frag Rounds: 135 on A, 3 fragments of 45 into B")
    # Shells (test shotgun, 70 a Regular blast).
    check(tot(6, "A", "hit") == 70 and tot(6, "B", "further") == 0, "Regular shells: 70 on A")
    check(tot(7, "A", "hit") == 70 and near(tot(7, "A", "dot"), 70) and got[7]["A"]["types"] == {"Bleed"} and tot(7, "B", "further") == 0,
          "Orichalcum Razor Buckshot: 70 on A, bleeds 70 over 3 s, nothing passes on")
    check(near(tot(8, "A", "hit"), 105, 4) and tot(8, "B", "further") == tot(8, "A", "hit") and tot(8, "C", "further") == 0
          and near(tot(8, "A", "dot"), tot(8, "A", "hit")) and near(tot(8, "B", "dot"), tot(8, "A", "hit")),
          "Daedric shells: 150% (105) on A, the same on B, each burns as much again")
    check(near(tot(9, "A", "hit"), 84, 2) and tot(9, "B", "further") == tot(9, "A", "hit") and tot(9, "C", "further") == 0,
          "Adamantium Penetrators: 120% (84) on A, the same on B, none on C")
    # Skills add up.
    check(tot(10, "A", "hit") == 135 and n(10, "B", "further") == 6, f"Dwemer + Pistols 100: 6 fragments into B ({n(10, 'B', 'further')})")
    a11, a12 = tot(11, "A", "hit"), tot(12, "A", "hit")
    check(a11 > 0 and tot(11, "B", "further") == a11 and tot(11, "C", "further") == 0, "Rifles 50 alone: A and B")
    check(a12 > 0 and tot(12, "B", "further") == a12 and tot(12, "C", "further") == a12 and tot(12, "D", "further") == 0,
          "Adamantium + Rifles 50: A, B and C at full damage, not D")
    # Daggerfall gives each its hit as its bonus (the harness stood in for it above).
    cs = (REPO / "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallAmmoTiers.cs").read_text(encoding="utf-8-sig")
    own = {(m[1], int(m[2])): float(m[3]) for m in re.finditer(r"new double\[\] \{ (Shells|Bullets), (\d+), ([\d.]+) \}", cs)}
    for (kind, tier, want, name) in (("Bullets", 4, 0.35, "Dwemer Frag Rounds"), ("Bullets", 5, 0.20, "Adamantium bullets"),
                                     ("Bullets", 9, 0.50, "Daedric bullets"), ("Shells", 5, 0.20, "Adamantium Penetrators"),
                                     ("Shells", 6, 0.00, "Orichalcum Razor Buckshot"), ("Shells", 9, 0.50, "Daedric shells")):
        check(own.get((kind, tier)) == want, f"Daggerfall: {name} hit {100 + want * 100:.0f}% (bonus {own.get((kind, tier))})")
    print(f"RESULT {'FAIL' if fails else 'PASS'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
