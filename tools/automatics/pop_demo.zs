version "4.10"

// Demo harness for the Automatics slow-band pop (tools/automatics/pop_demo.py). Not part of the game. Once the fake
// Daggerfall peer's Automatics 50 rules arrive, it gives the player DRLA's Battle Rifle (slow band, 4 tics) and puts two
// standing targets in front of the player (the second behind the first, for a bullet passing through). In "record"
// mode (dd_popdemo 1) it fires the rifle at them from tic 140, then turns aside to fire at the wall, while the exec'd
// script takes screenshots. In "play" mode (dd_popdemo 2) the player shoots by hand.

class PopDemoTarget : Actor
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

class PopDemo : EventHandler
{
	int phase, t, pops;

	override void WorldThingSpawned(WorldEvent e)
	{
		if (e.Thing && e.Thing is "DoomerfallAutomaticsPop") { pops++; Console.Printf("POPDEMO pop %d tic %d", pops, level.maptime); }
	}

	override void WorldTick()
	{
		PopDemoFeed.Sync();
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		let mode = CVar.FindCVar("dd_popdemo");
		if (!mo || !mode || level.maptime < 20) return;
		switch (phase)
		{
		case 0:
			if (Actor.DD_SheetValue(195) != 25) { if (level.maptime % 35 == 0) Console.Printf("POPDEMO waiting for rules"); break; }
			mo.GiveInventory("RLBattleRifle", 1);
			p.PendingWeapon = Weapon(mo.FindInventory("RLBattleRifle"));
			phase = 1;
			break;
		case 1:
			if (!p.ReadyWeapon || p.ReadyWeapon.GetClassName() != "RLBattleRifle" || !(p.WeaponState & WF_WEAPONREADY)) break;
			mo.angle = 0; mo.pitch = 0;
			Actor.Spawn("PopDemoTarget", mo.Vec3Angle(100, 0));
			Actor.Spawn("PopDemoTarget", mo.Vec3Angle(220, 0));
			Fill(p);
			Console.Printf("POPDEMO ready tic %d band %d", level.maptime, DoomerfallAutomaticBands.BandOf(p.ReadyWeapon));
			phase = mode.GetInt() == 1 ? 2 : 3;
			t = 0;
			break;
		case 2:
			if (level.maptime < 140) break; // the screenshot script starts at tic 120 (pop_demo.py)
			// Record: 40 tics at the targets, then 40 at the wall to the right, then stop.
			t++;
			if (t == 41) mo.angle = -50;
			p.attackdown = t <= 80;
			if (t <= 80 && (p.WeaponState & WF_WEAPONREADY)) mo.FireWeapon(null);
			Fill(p);
			if (t == 81) Console.Printf("POPDEMO fired, %d pops", pops);
			break;
		case 3:
			Fill(p); // play: keep the magazine topped up
			break;
		}
	}

	void Fill(PlayerInfo p)
	{
		let w = p.ReadyWeapon;
		if (!w) return;
		if (w.AmmoType2) { p.mo.GiveInventory(w.AmmoType2, 1); let r = p.mo.FindInventory(w.AmmoType2); if (r) r.Amount = max(r.Amount, 200); }
		if (!w.AmmoType1) return;
		p.mo.GiveInventory(w.AmmoType1, 1);
		let m = p.mo.FindInventory(w.AmmoType1);
		if (m && m.Amount < 6) m.Amount = max(m.MaxAmount, 1);
	}
}

// The fake peer writes the Automatics 50 rules in the sheet's reserved perk slots; this hands them to Doom's rules
// (needs +set dd_ruletest 1), as bands_test.zs's BandRuleFeed does.
class PopDemoFeed play
{
	static void Sync()
	{
		let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		if (!r) return;
		r.testRules = Actor.DD_SheetValue(2) == 1;
		for (int i = 0; i < DoomerfallRules.RuleCount; i++) r.testRule[i] = max(0, Actor.DD_SheetValue(155 + i));
	}
}
