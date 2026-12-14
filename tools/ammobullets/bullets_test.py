"""Card ammotypes bullets: Gemini Rounds, Small Gauge and Black Powder (DoomerfallAmmoBullets.zs).

1. Unchanged: DOOM.WAD E1M1, stock and with play_drlax.bat's DRLA set, no Doomerfall mod: tools/ammotypes/shot_test.py's
   pistol, shotgun and plasma rifle shots, in the engine under test and in the same engine with HEAD's three changed
   scripts put back. Every puff, projectile and damage must match.
2. Damage: DRLA, the Doomerfall mod, no Daggerfall. The harness sets the loaded ammo as Daggerfall would
   (DoomerfallAmmoTiers.loadedType/loadedTier) and gives the shot item. A test gun fires one bullet of 100 with no
   random roll at a target 64 units away: Regular 100, Gemini 2 x 70, Small Gauge 5 x 37, Black Powder 340.
3. Gemini, two enemies: a thin target straight ahead at 150 units and a wide one behind it. Each round's first bullet
   hits the thin one; the second, within its wider spread, often misses it and hits the one behind. Ammo used per shot
   is the same as with Regular.
4. Black Powder speed: the trigger held for 6 seconds on RLPistol, RLBattleRifle, RLChaingun and RLMinigun, first with
   Regular Bullets, then with Black Powder. Every shot's tic is logged; the mean time between the first 9 shots is compared.
   The Minigun must only not crash.

usage: python quiet_run.py --timeout 900 -- python tools/ammobullets/bullets_test.py <uzdoom.exe> <work folder>
"""
import re, shutil, statistics, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "ammotypes"))
import shot_test  # noqa: E402

IWAD, MODS, DRLA, MOD, BAD = shot_test.IWAD, shot_test.MODS, shot_test.DRLA, shot_test.MOD, shot_test.BAD
CHANGED = ["zscript/actors/inventory/stateprovider.zs", "zscript/actors/inventory/inventory.zs",
           "zscript/actors/player/player.zs",
           "zscript/actors/doom/weaponpistol.zs", "zscript/actors/doom/weaponshotgun.zs", "zscript/actors/doom/weaponssg.zs"]
BASE = "c72c96d6"  # the scripts before this card's change
GUNS = ["RLPistol", "RLBattleRifle", "RLChaingun", "RLMinigun"]
HOLD = 210

HARNESS = """version "4.10"
class E2Bullets : EventHandler
{
	int step, phase, phaseTic, shotNo;
	Actor near, thin, wide;
	Array<int> tiers;

	static void Load(int tier)
	{
		let t = DoomerfallAmmoTiers.Get();
		t.loadedType = 0;
		t.loadedTier = tier;
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		String who = e.Thing == near ? "near" : e.Thing == thin ? "thin" : e.Thing == wide ? "wide" : "";
		if (who != "") Console.Printf("E2B damage %d %s %d", shotNo, who, e.Damage);
	}

	void Fire(PlayerPawn mo, String what)
	{
		let p = mo.player;
		shotNo++;
		let w = p.ReadyWeapon;
		int before = mo.CountInv(w.AmmoType1);
		Console.Printf("E2B fire %d %s %s", shotNo, what, w.GetClassName());
		mo.FireWeapon(null);
		Console.Printf("E2B used %d %d", shotNo, before - mo.CountInv(w.AmmoType1));
	}

	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 15) return;
		if (level.maptime == 15)
		{
			DoomerfallAmmoShots.Get().FindEffects(); // as a bridge session does on its first tick
			mo.GiveInventory("E2Spy", 1); // first, so last in the list: it sees the shot after the ammo changed it
			mo.GiveInventory("DoomerfallAmmoShot", 1);
			mo.GiveInventory("DoomerfallPowderPause", 1);
			mo.GiveInventory("E2Presser", 1); // last, so first in the list: it presses before the pause hides
			mo.GiveInventory("E2Gun", 1);
			mo.GiveInventory("E2ProjGun", 1);
			mo.GiveInventory("E2RailGun", 1);
			mo.GiveInventory("DoomerfallDamagePool", 1); // as with a Daggerfall character: hit parts add their bonuses
			mo.GiveInventory("Clip", 400);
			p.PendingWeapon = Weapon(mo.FindInventory("E2Gun"));
			near = Actor.Spawn("E2Target", mo.Vec3Angle(64, mo.angle), NO_REPLACE);
			step = 0; phaseTic = 30;
			return;
		}
		let presser = E2Presser(mo.FindInventory("E2Presser"));
		let ready = (p.WeaponState & WF_WEAPONREADY) && p.PendingWeapon == WP_NOCHANGE && p.ReadyWeapon;
		let clip = mo.FindInventory("Clip");
		if (clip) clip.Amount = max(clip.Amount, 300);
		// Part 2: 3 shots for each ammo with the test gun at the near target.
		static const int Tiers[] = { 0, 3, 6, 8 };
		if (step < 12)
		{
			if (ready && level.maptime - phaseTic > 20)
			{
				Load(Tiers[step / 3]);
				mo.angle = mo.AngleTo(near); mo.pitch = 0;
				Fire(mo, "damage" .. Tiers[step / 3]);
				step++; phaseTic = level.maptime;
			}
			return;
		}
		// Part 3: Gemini, a thin target ahead and a wide one behind it.
		if (step == 12)
		{
			if (near) near.Destroy();
			thin = Actor.Spawn("E2Thin", mo.Vec3Angle(150, mo.angle), NO_REPLACE);
			wide = Actor.Spawn("E2Wide", mo.Vec3Angle(200, mo.angle), NO_REPLACE);
			step++; phaseTic = level.maptime;
			return;
		}
		if (step < 33)
		{
			if (ready && level.maptime - phaseTic > 20)
			{
				Load(step < 23 ? 3 : 0);
				mo.angle = mo.AngleTo(thin); mo.pitch = mo.PitchTo(thin, mo.player.viewz - mo.pos.z, thin.height / 2);
				Fire(mo, step < 23 ? "twin" : "twinreg");
				step++; phaseTic = level.maptime;
			}
			return;
		}
		// Part 4: hold the trigger on each gun, Regular then Black Powder.
		if (step == 33) { if (thin) thin.Destroy(); if (wide) wide.Destroy(); near = Actor.Spawn("E2Target", mo.Vec3Angle(96, mo.angle), NO_REPLACE); step = 40; phaseTic = level.maptime; return; }
		// Part 5: guns the hook cannot change (a projectile, a rail) keep the tier's old bonus.
		static const String Old[] = { "E2ProjGun", "E2RailGun" };
		static const int OldTier[] = { 3, 6, 8 };
		if (step < 46)
		{
			int k = step - 40;
			let w = Weapon(mo.FindInventory(Old[k / 3]));
			if (p.ReadyWeapon != w) { if (p.PendingWeapon != w) p.PendingWeapon = w; return; }
			if (ready && level.maptime - phaseTic > 35)
			{
				Load(OldTier[k % 3]);
				mo.angle = mo.AngleTo(near); mo.pitch = mo.PitchTo(near, mo.player.viewz - mo.pos.z, near.height / 2);
				Fire(mo, "old" .. OldTier[k % 3] .. Old[k / 3]);
				step++; phaseTic = level.maptime;
			}
			return;
		}
		if (step == 46) { if (level.maptime - phaseTic < 35) return; if (near) near.Destroy(); step = 100; phase = 0; phaseTic = level.maptime; }
		int g = (step - 100) / 2;
		static const String Guns[] = { %GUNS% };
		if (g >= Guns.Size())
		{
			presser.holding = false;
			if (level.maptime - phaseTic > 35) { Console.Printf("E2B done"); step = 999; }
			return;
		}
		int tier = (step - 100) % 2 == 0 ? 0 : 8;
		if (phase == 0)
		{
			presser.holding = false;
			class<Weapon> k = Guns[g];
			if (!mo.FindInventory(k)) mo.GiveInventory(k, 1);
			let w = Weapon(mo.FindInventory(k));
			if (p.ReadyWeapon != w) p.PendingWeapon = w;
			if (w.AmmoType1) { let m = mo.FindInventory(w.AmmoType1); if (!m) { mo.GiveInventory(w.AmmoType1, 1); m = mo.FindInventory(w.AmmoType1); } if (m) m.Amount = m.MaxAmount; }
			Load(tier);
			if (ready && p.ReadyWeapon == w && level.maptime - phaseTic > 35)
			{
				Console.Printf("E2B hold %s %d start %d mag %d", Guns[g], tier, level.maptime, mo.CountInv(w.AmmoType1));
				shotNo++;
				presser.holding = true; phase = 1; phaseTic = level.maptime;
			}
			return;
		}
		if (level.maptime - phaseTic >= %HOLD%)
		{
			let hw = p.ReadyWeapon;
			Console.Printf("E2B hold %s %d end %d mag %d", Guns[g], tier, level.maptime, hw ? mo.CountInv(hw.AmmoType1) : -1);
			presser.holding = false; phase = 0; phaseTic = level.maptime; step++;
		}
	}
}

// Holds the trigger down while the gun ticks (before Black Powder's pause looks at it).
class E2Presser : Inventory
{
	bool holding;
	override void DD_AroundWeapon(bool after)
	{
		if (!after && holding && owner && owner.player) owner.player.cmd.buttons |= BT_ATTACK;
	}
}

// Logs every shot the hook sees.
class E2Spy : Inventory
{
	override void ModifyShot(DDShot s)
	{
		if (s.pellets + s.extra <= 0 && s.kind != DDShot.Projectile) return; // held back: fires nothing
		Console.Printf("E2B shot %d %s kind %d pellets %d extra %d damage %.2f", level.maptime, s.weap ? s.weap.GetClassName() : 'None', s.kind, s.pellets, s.extra, s.damage);
	}
}

class E2Target : Actor
{
	Default { Health 1000000; Radius 24; Height 56; Mass 100000; +SHOOTABLE +SOLID +NODAMAGETHRUST +NOGRAVITY }
	States { Spawn: TROO A -1; Stop; }
}
class E2Thin : E2Target { Default { Radius 2; Height 56; } }
class E2Wide : E2Target { Default { Radius 40; Height 100; } }

// A projectile of exactly 100 and a rail of 100: shots the hook cannot change.
class E2Bolt : Actor
{
	Default { Projectile; Radius 4; Height 4; Speed 40; DamageFunction 100; }
	States { Spawn: BAL1 A -1; Stop; Death: BAL1 C 2; Stop; }
}
class E2ProjGun : Pistol
{
	States
	{
	Fire:
		PISG B 6 A_FireProjectile("E2Bolt");
		PISG C 4;
		Goto Ready;
	}
}
class E2RailGun : Pistol
{
	States
	{
	Fire:
		PISG B 6 A_RailAttack(100, 0, true, 0, 0, RGF_SILENT | RGF_NOPIERCING);
		PISG C 4;
		Goto Ready;
	}
}

// One bullet of 100, no random roll; an accurate first shot.
class E2Gun : Pistol
{
	States
	{
	Fire:
		PISG B 6 A_FireBullets(5.6, 0, 1, 100, "BulletPuff", FBF_USEAMMO | FBF_NORANDOM);
		PISG C 4;
		Goto Ready;
	}
}
"""


def harness(work):
    path = work / "e2bullets.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", HARNESS.replace("%GUNS%", ", ".join(f'"{g}"' for g in GUNS)).replace("%HOLD%", str(HOLD)))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "E2Bullets" }\n')
    return path


def old_engine(exe, work):
    olddir = work / "old-engine"
    olddir.mkdir(exist_ok=True)
    for f in exe.parent.iterdir():
        if f.is_file() and f.name != "uzdoom.pk3":
            shutil.copy2(f, olddir / f.name)
    with zipfile.ZipFile(exe.parent / "uzdoom.pk3") as src, zipfile.ZipFile(olddir / "uzdoom.pk3", "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename in CHANGED:
                data = subprocess.run(["git", "show", f"{BASE}:UZDoom/wadsrc/static/" + item.filename], cwd=REPO,
                                      capture_output=True, check=True).stdout
            dst.writestr(item, data)
    return olddir / exe.name


def run(exe, files, work, name, timeout=300, done="E2B done", skill=3, iwad=IWAD, level="E1M1"):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(iwad), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "-rngseed", "777", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320",
            "-height", "200", "-skill", str(skill), "+map", level]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                time.sleep(0.3)
                text = out.read_text(errors="replace")
                if done in text or BAD.search(text):
                    time.sleep(0.5)
                    break
        finally:
            alive = p.poll() is None
            if alive:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    fails = 0

    def check(ok, what):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}", flush=True)

    # 1. Unchanged without the mod.
    old = old_engine(exe, work)
    h0 = shot_test.harness(work, 0)
    for setname, files in (("stock", [h0]), ("drla", [MODS / n for n in DRLA] + [h0])):
        got = {}
        for which, e in (("new", exe), ("old", old)):
            lines = shot_test.run(e, files, work, f"{setname}-{which}")
            bad = [l for l in lines if BAD.search(l)]
            got[which] = shot_test.shots(lines)
            n = sum(len(s[1]) for s in got[which].values())
            check(not bad and any("E1AMMO done" in l for l in lines) and n > 0,
                  f"{setname} {which}: E1M1 ran, {len(got[which])} shots, {n} puffs and projectiles {bad[:2]}")
        check(got["new"] == got["old"], f"{setname}: every puff, projectile and damage the same with and without the change")

    # 2-4. With DRLA and the mod.
    lines = run(exe, [MODS / n for n in DRLA] + [MOD, harness(work)], work, "bullets", timeout=400)
    bad = [l for l in lines if BAD.search(l)]
    check(not bad and any("E2B done" in l for l in lines), f"bullets: ran to the end without an error {bad[:3]}")

    fires, dmg = {}, {}
    for l in lines:
        m = re.search(r"E2B fire (\d+) (\S+) (\S+)", l)
        if m:
            fires[int(m[1])] = m[2]
        m = re.search(r"E2B damage (\d+) (\S+) (\d+)", l)
        if m:
            dmg.setdefault(int(m[1]), []).append((m[2], int(m[3])))
    expect = {"damage0": (1, (100, 100)), "damage3": (2, (140, 140)), "damage6": (5, (184, 186)), "damage8": (1, (340, 340))}
    names = {"damage0": "Regular", "damage3": "Gemini Rounds", "damage6": "Small Gauge", "damage8": "Black Powder"}
    for what, (hits, (lo, hi)) in expect.items():
        shots = [dmg.get(n, []) for n, w in fires.items() if w == what]
        totals = [sum(d for _, d in s) for s in shots]
        counts = [len(s) for s in shots]
        print(f"    {names[what]}: hits per shot {counts}, damage per shot {totals}, each {[d for _, d in shots[0]] if shots else []}")
        check(len(shots) == 3 and all(c == hits for c in counts) and all(lo <= t <= hi for t in totals),
              f"{names[what]}: {hits} hit(s) a shot, total {lo}-{hi} (100 = Regular)")

    twin = [n for n, w in fires.items() if w == "twin"]
    both = [n for n in twin if {w for w, _ in dmg.get(n, [])} == {"thin", "wide"}]
    per = {n: sorted(w for w, _ in dmg.get(n, [])) for n in twin}
    print(f"    Gemini at a thin and a wide target: {per}")
    check(len(both) > 0, f"Gemini: a round's two bullets hit two different targets ({len(both)} of {len(twin)} rounds)")
    used = {}
    for l in lines:
        m = re.search(r"E2B used (\d+) (\d+)", l)
        if m:
            used[int(m[1])] = int(m[2])
    g_used = [used[n] for n in twin if n in used]
    r_used = [used[n] for n, w in fires.items() if w == "twinreg" and n in used]
    print(f"    ammo per round: Gemini {g_used}, Regular {r_used}")
    check(g_used and r_used and set(g_used) == set(r_used) == {1}, "Gemini uses one round a shot, as Regular does")

    # 5. Guns the hook cannot change keep the tier's old bonus.
    for gun, label in (("E2ProjGun", "projectile"), ("E2RailGun", "rail")):
        for tier, want in ((3, 135), (6, 170), (8, 200)):
            got = [sum(d for _, d in dmg.get(n, [])) for n, w in fires.items() if w == f"old{tier}{gun}"]
            check(len(got) == 1 and want <= got[0] <= want + 1, f"{label} gun, tier {tier}: old bonus kept, 100 -> {got} (want {want})")

    # 4. Black Powder speed.
    hold, cur, mags = {}, None, {}
    for l in lines:
        m = re.search(r"E2B hold (\S+) (\d+) start (\d+) mag (-?\d+)", l)
        if m:
            cur = (m[1], int(m[2])); hold[cur] = []; mags[cur] = [int(m[4])]
            continue
        m = re.search(r"E2B hold \S+ \d+ end \d+ mag (-?\d+)", l)
        if m and cur:
            mags[cur].append(int(m[1]))
            cur = None
        m = re.search(r"E2B shot (\d+) (\S+) kind", l)
        if m and cur and m[2] == cur[0]:
            hold[cur].append(int(m[1]))
    for gun in GUNS:
        reg, bp = sorted(set(hold.get((gun, 0), []))), sorted(set(hold.get((gun, 8), [])))
        gap = lambda t: (t[:9][-1] - t[0]) / (len(t[:9]) - 1) if len(t) > 2 else 0  # mean over the first 9 shots
        print(f"    {gun}: Regular {len(reg)} shots, {gap(reg):.2f} tics apart; Black Powder {len(bp)} shots, {gap(bp):.2f} tics apart; "
              f"BP tics {bp[:8]}")
        used = mags.get((gun, 8), [0, 0])
        if gun == "RLChaingun":
            check(len(used) == 2 and used[0] - used[1] == len(bp),
                  f"{gun}: Black Powder used {used[0] - used[1] if len(used) == 2 else '?'} rounds for {len(bp)} shots (held-back shots give theirs back)")
        if gun == "RLMinigun":
            check((gun, 8) in hold, f"{gun}: Black Powder held for {HOLD} tics without a crash")
            continue
        ratio = gap(bp) / gap(reg) if gap(reg) else 0
        check(len(reg) > 2 and len(bp) > 2 and 1.9 <= ratio <= 2.6,
              f"{gun}: Black Powder fires {ratio:.2f}x slower than Regular (half speed or a little less)")
    pauses = [l.strip() for l in lines if "POWDER" in l]
    for l in pauses[:6]:
        print("   ", l)
    print(f"RESULT {'FAIL' if fails else 'PASS'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
