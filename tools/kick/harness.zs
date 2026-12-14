version "4.10"

// Kick test harness (tools/kick/kicktest.py). DOOM.WAD E1M1, -nomonsters, with a fake Daggerfall peer.
//   Poses: the fist, a small gun (pistol) and a large gun (rocket launcher) each held with a kick frozen on its hit
//          frame (LEG2 D) for PoseTics, for screenshots taken by the command line's waits.
//   Damage: for each sheet config the runner sends (KICKTEST want <cfg>), Kicks kicks with the pistol out, firing the
//          pistol during each kick, then Kicks punches with the fist. Every hit on the dummy is logged with what
//          DoomerfallShots and DoomerfallAttributeEffects say dealt it.
class KickDummy : Actor
{
	Default
	{
		Health 1000000;
		Radius 20;
		Height 56;
		Mass 100000;
		+SHOOTABLE
		+SOLID
		+ISMONSTER
		+NOPAIN
		+DONTTHRUST
	}
	States { Spawn: POSS A -1; Stop; }
}

class KickTest : EventHandler
{
	const PoseStart = 100;
	const PoseTics = 350;
	const Kicks = 8;
	const Gap = 30;
	static const String cfgs[] = { "s0k10", "s0k90", "s100k10", "s100k90" };
	static const int cfgStr[] = { 0, 0, 100, 100 };
	static const int cfgSkill[] = { 10, 90, 10, 90 };
	Actor dummy;
	Weapon lastHeld; // the held weapon at the end of the last tic (during a kick's hit the fist stands in for it)
	int cfg, phase, phaseTic, count;
	bool asked, holding;
	String mode;

	bool Drla() { Name n = "RLFist"; class<Actor> c = n; return c != null; }

	class<Weapon> Gun(int which)
	{
		static const Name stock[] = { 'Fist', 'Pistol', 'RocketLauncher' };
		static const Name drla[] = { 'RLFist', 'RLPistol', 'RLRocketLauncher' };
		class<Weapon> c = Drla() ? drla[which] : stock[which];
		return c;
	}

	void Hold(PlayerInfo p, int which)
	{
		let mo = p.mo;
		let wc = Gun(which);
		if (!mo.FindInventory(wc)) mo.GiveInventory(wc, 1);
		let w = Weapon(mo.FindInventory(wc));
		if (w && p.ReadyWeapon != w) p.PendingWeapon = w;
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (e.Thing != dummy || !e.DamageSource || !e.DamageSource.player) return;
		let p = e.DamageSource.player;
		class<Weapon> gun;
		int skill;
		DoomerfallShotTag tag;
		bool found = DoomerfallShots.Find(e.DamageSource, e.Inflictor, gun, skill, tag);
		Console.Printf("KICKTEST hit cfg=%s mode=%s inflictor=%s dmg=%d gun=%s skill=%d held=%s tic=%d", cfgs[min(cfg, 3)], mode,
			e.Inflictor ? e.Inflictor.GetClassName() : 'None', e.Damage, found && gun ? gun.GetClassName() : 'None', skill,
			lastHeld ? lastHeld.GetClassName() : 'None', level.maptime);
		dummy.health = 1000000;
	}

	override void WorldTick()
	{
		if (consoleplayer < 0 || !players[consoleplayer].mo) return;
		let p = players[consoleplayer];
		let mo = p.mo;
		int t = level.maptime;
		lastHeld = p.ReadyWeapon;
		if (t == 5)
		{
			mo.GiveInventory("Clip", 200);
			mo.GiveInventory("RocketAmmo", 20);
		}
		if (t < PoseStart) return;
		let psp = p.FindPSprite(DoomerfallKicker.Layer);
		// Poses for the screenshots.
		if (t < PoseStart + 3 * PoseTics)
		{
			int which = (t - PoseStart) / PoseTics, at = (t - PoseStart) % PoseTics;
			if (at == 0) { if (psp) psp.Destroy(); psp = null; holding = false; Hold(p, which); }
			if (at == 80) EventHandler.SendNetworkEvent("dd_kick");
			if (!holding && psp && psp.CurState && psp.CurState.sprite == Actor.GetSpriteIndex('LEG2') && psp.CurState.Frame == 3)
			{
				psp.Tics = -1;
				holding = true;
				Console.Printf("KICKTEST pose %s held=%s tic=%d", Gun(which).GetClassName(), p.ReadyWeapon.GetClassName(), t);
			}
			return;
		}
		if (t == PoseStart + 3 * PoseTics)
		{
			if (psp) psp.Destroy();
			dummy = Actor.Spawn("KickDummy", mo.Vec3Angle(mo.radius + 40, mo.angle), NO_REPLACE);
			Console.Printf("KICKTEST dummy %d", dummy != null);
		}
		if (cfg >= cfgs.Size() || !dummy) { if (cfg >= cfgs.Size() && phase == 0) { Console.Printf("KICKTEST done"); phase = 9; } return; }
		if (phase == 0)
		{
			if (!asked) { Console.Printf("KICKTEST want %s", cfgs[cfg]); asked = true; }
			if (DoomerfallRules.Stat(DoomerfallRules.StatStrength) == cfgStr[cfg] && Actor.DD_SheetSkill(30) == cfgSkill[cfg])
			{
				Console.Printf("KICKTEST config %s str=%d h2h=%d", cfgs[cfg], cfgStr[cfg], Actor.DD_SheetSkill(30));
				phase = 1; phaseTic = t; count = 0; mode = "kick"; Hold(p, 1);
			}
			return;
		}
		int at = t - phaseTic - 50;
		if (at < 0) return;
		mo.angle = mo.AngleTo(dummy);
		mo.pitch = 0;
		if (phase == 1)
		{
			if (at % Gap == 0) { EventHandler.SendNetworkEvent("dd_kick"); count++; }
			// The pistol fires during each kick (a few tics in), as a held trigger would.
			if (at % Gap == 4 && (p.WeaponState & WF_WEAPONREADY)) { mo.FireWeapon(null); Console.Printf("KICKTEST fire tic=%d", t); }
			if (count > Kicks && at % Gap == Gap - 1) { phase = 2; phaseTic = t; count = 0; mode = "punch"; Hold(p, 0); }
			return;
		}
		if (phase == 2)
		{
			if (at % Gap == 0 && (p.WeaponState & WF_WEAPONREADY)) { mo.FireWeapon(null); count++; }
			if (count >= Kicks && at % Gap == Gap - 1) { cfg++; phase = 0; asked = false; }
		}
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		Console.Printf("KICKTEST net %s tic=%d", e.Name, level.maptime);
	}
}
