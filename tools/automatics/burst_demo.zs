version "4.10"

// Demo harness for the Automatics burst reset (tools/automatics/burst_demo.py, burstreset 01). Not part of the game.
// Once the fake Daggerfall peer's burst rules arrive (Automatics 25: +30% on the first 3 shots of a burst), it gives the
// player the stock Chaingun (and DRLA's Battle Rifle when DRLA is loaded), keeps the ammo topped up and puts a row of
// standing targets in front. Damage numbers are on: tap the trigger and each tap's first 3 shots hit harder.

class BurstDemoTarget : Actor
{
	Default
	{
		Health 1000000;
		Radius 20;
		Height 56;
		+SHOOTABLE
		+SOLID
		+DONTTHRUST
	}
	States { Spawn: POSS A -1; Stop; }
}

class BurstDemo : EventHandler
{
	int phase;

	override void WorldTick()
	{
		BurstDemoFeed.Sync();
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 20) return;
		if (phase == 0)
		{
			if (Actor.DD_SheetValue(157) != 3) { if (level.maptime % 35 == 0) Console.Printf("BURSTDEMO waiting for rules"); return; }
			mo.GiveInventory("Chaingun", 1);
			String rifleName = "RLBattleRifle"; // a name, so the harness also loads without DRLA
			class<Inventory> rifle = rifleName;
			if (rifle) mo.GiveInventory(rifle, 1);
			p.PendingWeapon = Weapon(mo.FindInventory("Chaingun"));
			for (int i = -1; i <= 1; i++) Actor.Spawn("BurstDemoTarget", mo.Vec3Angle(160, mo.angle + 12 * i));
			Console.Printf("BURSTDEMO ready tic %d", level.maptime);
			phase = 1;
		}
		Fill(p);
	}

	void Fill(PlayerInfo p)
	{
		let w = p.ReadyWeapon;
		if (!w) return;
		if (w.AmmoType2) { p.mo.GiveInventory(w.AmmoType2, 1); let r = p.mo.FindInventory(w.AmmoType2); if (r) r.Amount = max(r.Amount, 200); }
		if (!w.AmmoType1) return;
		p.mo.GiveInventory(w.AmmoType1, 1);
		let m = p.mo.FindInventory(w.AmmoType1);
		if (m && m.Amount < 6) m.Amount = max(m.MaxAmount, 50);
	}
}

// The fake peer writes the burst rules in the sheet's reserved perk slots; this hands them to Doom's rules (needs
// +set dd_ruletest 1), as automatics_test.zs's PerkRuleFeed does.
class BurstDemoFeed play
{
	static void Sync()
	{
		let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		if (!r) return;
		r.testRules = Actor.DD_SheetValue(2) == 1;
		for (int i = 0; i < DoomerfallRules.RuleCount; i++) r.testRule[i] = max(0, Actor.DD_SheetValue(155 + i));
	}
}
