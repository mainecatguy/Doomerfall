version "4.10"

// Test only, loaded by tools/damagestacking/stacking_test.py (fake Daggerfall peer) as its own pk3. Measures the
// player's stacked hit damage (DoomerfallDamagePool) with a real character sheet: attributes and skills, no hand-picked
// rule set. Each case holds a stock weapon (no switch animation) and deals Shots real hits of 1000 to a dummy:
//   shotgun   LineAttack (a puff hit, as a pellet)               Strength, Agility, Shotguns
//   chaingun  LineAttack without the trigger (no burst)          Strength, Agility, Automatics (+ slow band flat)
//   burst     LineAttack with the trigger down, all in one tic   + Automatics 25 burst
//   direct    DamageMobj by a rocket DoomerfallShots tagged      Strength, Agility, Explosives, Explosives 50 direct
//   splash    the same with DMG_EXPLOSION (rolls no Luck: not a real blast)
//   pistol    LineAttack                                         Agility, Pistols x multipliers, Pistols 50 pool (first hit)
//   fist      LineAttack                                         Strength melee
// Prints "STACK case <cfg> <case> n=<hits> median=<d> max=<d> first=<d>" and, when the sheet changes, waits for
// "STACK want <cfg>" to be answered. "STACK done" at the end.
class StackDummy : Actor
{
	Default
	{
		Health 1000000000;
		Radius 8;
		Height 128;
		+SHOOTABLE
		+ISMONSTER
		+NOGRAVITY
		+NOBLOOD
		+NOPAIN
		+DONTTHRUST
	}
}

class StackTest : StaticEventHandler
{
	const Shots = 400;
	const Gap = 20; // tics between cases (more than the burst reset)
	static const String Cfgs[] = { "full", "low" };
	static const String Cases[] = { "shotgun", "chaingun", "burst", "direct", "splash", "pistol", "fist" };
	static const String Guns[] = { "Shotgun", "Chaingun", "Chaingun", "RocketLauncher", "RocketLauncher", "Pistol", "Fist" };

	int cfg, cs, wait, asked;

	override void WorldTick()
	{
		let p = players[consoleplayer];
		let mo = p.mo;
		if (!mo) return;
		mo.Vel = (0, 0, 0);
		if (cfg >= Cfgs.Size()) return;
		if (asked <= cfg)
		{
			Console.Printf("STACK want %s", Cfgs[cfg]);
			asked = cfg + 1;
			wait = 0;
			return;
		}
		// The sheet for this config has arrived when Strength reads its value (100 full, 0 low) and the pool exists.
		int s = Actor.DD_SheetStat(0);
		if (s != (cfg == 0 ? 100 : 0) || !mo.FindInventory("DoomerfallDamagePool")) return;
		if (++wait < Gap) return;
		wait = 0;
		RunCase(p, cfg, cs);
		if (++cs >= Cases.Size()) { cs = 0; cfg++; }
		if (cfg >= Cfgs.Size()) Console.Printf("STACK done");
	}

	void RunCase(PlayerInfo p, int c, int k)
	{
		let mo = p.mo;
		class<Weapon> wc = Guns[k];
		let w = Weapon(mo.FindInventory(wc));
		if (!w) { mo.GiveInventory(wc, 1); w = Weapon(mo.FindInventory(wc)); }
		if (!w) { Console.Printf("STACK missing %s", Guns[k]); return; }
		let prev = p.ReadyWeapon;
		p.ReadyWeapon = w;
		bool down = p.attackdown;
		p.attackdown = Cases[k] == "burst";
		Actor r;
		if (Cases[k] == "direct" || Cases[k] == "splash")
		{
			p.attackdown = true; // DoomerfallShots tags a projectile of the held gun fired with the trigger down
			r = Actor.Spawn("Rocket", mo.Vec3Angle(mo.radius + 8, mo.Angle, mo.Height / 2), NO_REPLACE);
			r.target = mo;
			DoomerfallShots.Tag(r);
			p.attackdown = false;
			r.SetOrigin(mo.Pos + (0, 0, -2000), false);
			r.bNoInteraction = true;
			r.Vel = (0, 0, 0);
		}
		Array<int> v;
		for (int i = 0; i < Shots; i++)
		{
			// A fresh dummy each hit, so Automatics' sunder (a damage-taken stack on the enemy) never joins in.
			let d = Actor.Spawn("StackDummy", mo.Vec3Angle(mo.radius + 20, mo.Angle), NO_REPLACE);
			int before = d.Health;
			if (r) d.DamageMobj(r, mo, 1000, 'None', Cases[k] == "splash" ? DMG_EXPLOSION : 0);
			else mo.LineAttack(mo.Angle, 128, 0, 1000, 'Hitscan', "BulletPuff");
			v.Push(before - d.Health);
			d.Destroy();
		}
		p.attackdown = down;
		if (r) r.Destroy();
		p.ReadyWeapon = prev;
		int first = v[0];
		v.Delete(0); // the median and max leave out the first hit (it alone takes the Pistols pool)
		Array<int> s;
		s.Copy(v);
		for (int i = 1; i < s.Size(); i++) for (int j = i; j > 0 && s[j - 1] > s[j]; j--) { int t = s[j]; s[j] = s[j - 1]; s[j - 1] = t; }
		Console.Printf("STACK case %s %s n=%d median=%d max=%d first=%d", Cfgs[c], Cases[k], Shots, s[s.Size() / 2], s[s.Size() - 1], first);
	}
}
