version "4.10"

// Paired test harness for the Rifles pools across a map change (tools/rifles/rifle_perks.py --travel). Not part of the
// game. Rifles skill 100 by dd_ruletest. Late on E1M1 it fires the Bolt-Action Rifle once, changes map to E1M2 with the
// player's inventory, and early on E1M2 (an earlier maptime than that shot) fires twice. On E1M2 both pools must work:
// the first shot gets a full bonus pool and the extra cripple.
class RifleTravel : StaticEventHandler
{
	const FirstShot = 700; // E1M1 maptime of the shot
	const NextShot = 105;  // E1M2 maptime of the first shot there
	int t, shots, failed, start;
	bool travelled;
	Actor target;

	override void WorldTick()
	{
		let p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || !DoomerfallRules.HasCharacter()) return;
		let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		r.testRules = true;
		for (int i = 0; i < DoomerfallRules.RuleCount; i++)
			r.testRule[i] = i >= DoomerfallRules.RifleDamageBp ? DoomerfallRules.Compute(i, 100) : 0;
		mo.health = p.health = 100;
		p.cheats |= CF_GODMODE; // E1M1's monsters must not kill the player mid-test (Daggerfall's hit points are real)

		bool second = level.mapname ~== "E1M2";
		if (second != travelled) return;
		class<Weapon> k = "DoomerfallBoltActionRifle";
		if (!mo.FindInventory(k)) { mo.GiveInventory(k, 1); mo.GiveInventory("Clip", 100); mo.GiveInventory("DoomerfallBoltActionRifleClip", 5); p.PendingWeapon = Weapon(mo.FindInventory(k)); }
		else if (!(p.ReadyWeapon is k) && p.PendingWeapon == WP_NOCHANGE) p.PendingWeapon = Weapon(mo.FindInventory(k)); // the travel can hand back another gun

		int at = second ? NextShot : FirstShot;
		if (!start)
		{
			// Fire from the first tic at or after the wanted maptime with the carbine ready.
			if (level.maptime < at - 1 || !(p.ReadyWeapon is k) || !(p.WeaponState & WF_WEAPONREADY)) return;
			start = level.maptime + 1;
		}
		t = level.maptime - start;
		if (t == -1 || t == 34)
		{
			if (target) target.Destroy();
			target = Actor.Spawn("RTTarget", mo.Vec3Angle(48, mo.angle));
		}
		// Two-tic pulls: one shot on E1M1; on E1M2 a second one 35 tics (half the refill) after the first.
		bool down = (t >= 0 && t < 2) || (second && t >= 35 && t < 37);
		if (down) { p.cmd.buttons |= BT_ATTACK; mo.CheckWeaponFire(); }
		else p.cmd.buttons &= ~BT_ATTACK;

		if (t == 20 || (second && t == 55))
		{
			let perks = DoomerfallRiflesPerks(mo.FindInventory("DoomerfallRiflesPerks"));
			let c = target ? DoomerfallCripple(target.FindInventory("DoomerfallCripple")) : null;
			double share = perks && perks.shotShare.Size() ? perks.shotShare[perks.shotShare.Size() - 1] : -1;
			int lost = target ? 20000 - target.health : 0;
			double cripple = c ? c.amountCripple : 0;
			Console.Printf("RIFLET travel %s maptime=%d lost=%d pool=%.3f cripple=%.4f", level.mapname, level.maptime, lost, share, cripple);
			shots++;
			// E1M1 and the first E1M2 shot: full pool and the +10% cripple. The second: about half a pool, no extra cripple.
			bool full = shots < 3;
			bool ok = lost > 0 && (full ? share == 1 && cripple >= 0.10 : share > 0.3 && share < 0.7 && cripple < 0.10);
			if (!ok) { failed++; Console.Printf("RIFLET travel FAIL shot %d", shots); }
		}
		if (!second && t == 40)
		{
			travelled = true;
			start = 0;
			level.ChangeLevel("E1M2", 0, CHANGELEVEL_NOINTERMISSION);
		}
		if (second && t == 60)
		{
			Console.Printf("RIFLET travel result %s shots=%d", failed || shots != 3 ? "FAIL" : "PASS", shots);
			Console.Printf("RIFLET done");
		}
	}
}

class RTTarget : Actor
{
	Default
	{
		Monster;
		Health 20000;
		Radius 16;
		Height 56;
		+NOBLOOD
		+DONTTHRUST
		+NOGRAVITY
	}
	States { Spawn: PLAY A -1; Stop; }
}
