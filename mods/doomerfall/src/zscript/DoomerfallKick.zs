// Kick with any weapon out (owner, 2026-12-13; manual.md "Kick"). The Kick control ("netevent dd_kick", F by default,
// Doomerfall Controls) plays DRLA's fist kick (its AltFire, actors/weapons/standard/Fist.txt in DRLA and DRLA X, which
// are the same) on a screen layer of its own, so the held gun is never touched: it keeps firing, reloading and
// switching while the leg kicks, with no restriction on either.
//
//   - The leg is drawn behind the gun (a negative layer) in the place the fist's kick is drawn: the layer's own
//     position is the weapon layer's resting one (0, WEAPONTOP), not added to the gun's (which recoils and lowers), and
//     it does not bob, as the fist does not while kicking.
//   - Same timing, damage, reach (96), puffs, sounds, recoil, fatigue and boot effects as the fist's kick. With DRLA its
//     own puffs, recoil, boots (Shockwave, Leonidas), Torgue set and Berserker perk are used; without DRLA the kick is
//     the plain one, with this mod's copies of its puffs, art and sounds (credits.txt). The fist's own frames before
//     and after the leg (FSTI) are blank here, so a kick takes as long as the fist's.
//   - Fatigue: with DRLA the kick takes RLStamina as the fist's does, which DoomerfallFistFatigue reports to Daggerfall
//     (0.4 for a plain kick). Without DRLA it reports the same points itself.
//   - While a kick's hit or boot wave runs (one action, inside a tic), the player's fist stands in as the held weapon,
//     so everything that judges a hit by the weapon (Hand-to-Hand skill and its XP, Strength's melee bonus, gun
//     perks, materials and enchantments, DoomerfallShots' tags, DoomerfallCalm) treats the kick as the fist's, and
//     none of the gun's bonuses apply. The gun is put back before the action ends; nothing else runs in between.
//     What the kick spawns (boot waves, the Torgue blast) is tagged as the fist's there and then: UZDoom announces a
//     new actor (WorldThingSpawned) only on its first tick, when the gun is held again.
class DoomerfallKickEvents : EventHandler
{
	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == "dd_kick" && e.Player >= 0 && e.Player < MAXPLAYERS && playeringame[e.Player]) DoomerfallKicker.Start(players[e.Player]);
	}
}

// A CustomInventory, so its states run weapon-style actions (self the player, invoker this item). Its Use state fails,
// which keeps it in the inventory (with no Use state it would be used up as it is given).
class DoomerfallKicker : CustomInventory
{
	const Layer = -2600; // behind the gun (PSP_WEAPON is 1) and every overlay it draws in front of itself
	bool hitting;        // a kick's hit is running: the fist stands in for the held gun

	Default
	{
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		Inventory.MaxAmount 1;
	}

	// True while one of this player's kicks is hitting (DoomerfallShots counts the kick's spawns as fired).
	static bool Acting(PlayerInfo p)
	{
		let k = p && p.mo ? DoomerfallKicker(p.mo.FindInventory("DoomerfallKicker")) : null;
		return k && k.hitting;
	}

	static void Start(PlayerInfo p)
	{
		let mo = p.mo;
		if (!mo || mo.health <= 0 || !p.ReadyWeapon || p.IsTotallyFrozen())
		{
			DDLog.Debug("kick: not now (no body, dead, no weapon or frozen)");
			return;
		}
		let k = DoomerfallKicker(mo.FindInventory("DoomerfallKicker"));
		if (!k) k = DoomerfallKicker(mo.GiveInventoryType("DoomerfallKicker"));
		if (!k) return;
		let psp = p.FindPSprite(Layer);
		if (psp && psp.Caller == k && psp.CurState) return; // one kick at a time, as with the fist
		psp = p.GetPSprite(Layer); // made with the held gun as its caller: the kicker takes it over at once
		if (!psp) return;
		psp.Caller = k;
		psp.bAddWeapon = false;
		psp.bAddBob = false;
		psp.x = 0;
		psp.oldx = 0;
		psp.y = WEAPONTOP;
		psp.oldy = WEAPONTOP;
		psp.SetState(k.FindState("Kick"));
		DDLog.Debug(String.Format("kick: started with %s out", p.ReadyWeapon.GetClassName()));
	}

	// The fist (DRLA's RLFist replaces Fist). The player always has one (manual.md, "Your fists"); given back
	// without being raised if it is somehow missing.
	Weapon Fist(Actor mo)
	{
		class<Inventory> fc = (class<Inventory>)(Actor.GetReplacement("Fist"));
		if (!fc || !mo.player) return null;
		let w = Weapon(mo.FindInventory(fc));
		if (!w)
		{
			let pending = mo.player.PendingWeapon;
			mo.GiveInventory(fc, 1);
			mo.player.PendingWeapon = pending;
			w = Weapon(mo.FindInventory(fc));
		}
		return w;
	}

	static bool Has(Actor mo, Name item)
	{
		class<Inventory> c = item; // looked up at run time: null without DRLA
		return c && mo.CountInv(c) > 0;
	}

	// A DRLA class if DRLA is loaded, else ours ('None': nothing).
	static class<Actor> Puff(Name drla, Name own)
	{
		class<Actor> c = drla;
		if (!c) c = own;
		return c;
	}

	// DRLA's stamina cost of a kick move; see the header for how it becomes fatigue.
	action void DD_KickStamina(int points)
	{
		if (points <= 0) return;
		Name staminaName = "RLStamina";
		class<Inventory> stamina = staminaName;
		if (stamina) A_TakeInventory(stamina, points);
		else if (Actor.DD_SheetStat(0) >= 0) EventHandler.SendNetworkEvent(String.Format("dff_stamina:%d", points));
	}

	// The fist's recoil and swing, then the boots' kick (Fist.txt KickContinue).
	action state DD_KickStart()
	{
		Name recoilName = "RLKickRecoil"; // DRLA's DECORATE classes: looked up at run time
		class<Actor> recoil = recoilName;
		if (recoil) A_SpawnItemEx(recoil, 0, 0, 0, 0, 0, 0, 0, SXF_NOCHECKPOSITION | SXF_SETMASTER);
		A_StartSound("doomerfall/kick/swing", DoomerfallKicker.SwingChannel, CHANF_DEFAULT, 1, 1.8);
		if (DoomerfallKicker.Has(self, "RLShockwaveBootsToken")) return ResolveState("Shockwave");
		if (DoomerfallKicker.Has(self, "RLLeonidasBootsToken")) return ResolveState("Sparta");
		return null;
	}

	const SwingChannel = 12; // not CHAN_WEAPON, which would cut off the gun's own sounds
	const BootsChannel = 13;

	// The kick's hit, as the fist (header). mode: 0 the plain kick, 1 Shockwave boots, 2 Leonidas boots. Numbers are
	// DRLA's Fist.txt: damage multiplier x random(12, 24) at 96 units, stamina, puff and life steal by Berserker perk
	// (DRLA's "commando") and berserk (PowerStrength).
	action void DD_KickHit(int mode)
	{
		if (!player || health <= 0) return;
		bool commando = DoomerfallKicker.Has(self, "RLBerserkerPerk");
		bool berserk = CountInv("PowerStrength") > 0;
		int pick = (commando ? 2 : 0) + (berserk ? 1 : 0);
		static const int staminaCost[] = { 10, 8, 5, 0 };
		static const int plainMult[] = { 2, 10, 3, 15 };
		static const int spartaMult[] = { 4, 20, 7, 35 };
		static const int spartaCrit[] = { 500, 1000, 750, 1500 };
		class<Actor> kickPuff = DoomerfallKicker.Puff('RLKickPuff', 'DoomerfallKickPuff');
		class<Actor> noGibPuff = DoomerfallKicker.Puff('RLNoGibKickPuff', 'DoomerfallNoGibKickPuff');

		Weapon held = player.ReadyWeapon;
		Weapon fist = invoker.Fist(self);
		if (fist) player.ReadyWeapon = fist;
		invoker.hitting = true;
		if (mode == 1)
		{
			A_StartSound("misc/shockwaveboots", DoomerfallKicker.BootsChannel, CHANF_DEFAULT, 1, 1.3);
			DD_KickStamina(commando ? 5 : 10); // DRLA takes the shockwave kick's stamina twice
		}
		DD_KickStamina(staminaCost[pick]);
		if (mode == 2)
		{
			bool crit = random[DDKick](0, 255) < 32; // A_Jump(32, 2)
			if (crit) A_CustomPunch(spartaCrit[pick], true, 0, DoomerfallKicker.Puff('RLSpartaKickPuff', 'DoomerfallKickPuff'), 96, 0.01);
			else A_CustomPunch(spartaMult[pick] * random(12, 24), true, 0, kickPuff, 96, berserk ? 0.01 : 0);
		}
		else
		{
			A_CustomPunch(plainMult[pick] * random(12, 24), true, 0, berserk ? kickPuff : noGibPuff, 96, mode == 1 && berserk ? 0.01 : 0);
			if (mode == 1) DoomerfallShots.Tag(A_FireProjectile(DoomerfallKicker.Puff('RLShockwaveBootsWave', 'None'), 0, false, 4, 8));
			Name torgueName = "RLTorgueBootsExplosion";
			class<Actor> torgue = torgueName;
			if (mode == 0 && torgue && DoomerfallKicker.Has(self, "RLTorgueSetBonusActive"))
			{
				bool spawned;
				Actor blast;
				[spawned, blast] = A_SpawnItemEx(torgue, 32, 4, 48, 0, 0, 0, 0, SXF_NOCHECKPOSITION);
				DoomerfallShots.Tag(blast);
			}
		}
		invoker.hitting = false;
		if (fist && player.ReadyWeapon == fist) player.ReadyWeapon = held;
	}

	// The Shockwave boots' waves after the hit, as the fist.
	action void DD_KickWave()
	{
		if (!player || health <= 0) return;
		Weapon held = player.ReadyWeapon;
		Weapon fist = invoker.Fist(self);
		if (fist) player.ReadyWeapon = fist;
		invoker.hitting = true;
		DoomerfallShots.Tag(A_FireProjectile(DoomerfallKicker.Puff('RLShockwaveBootsWave', 'None'), 0, false, 4, 8));
		invoker.hitting = false;
		if (fist && player.ReadyWeapon == fist) player.ReadyWeapon = held;
	}

	// Fist.txt's kicks, with its leg (LEG2) renamed DFLG so no other mod's LEG2 (Schism's gibs) can replace it, and
	// its fist frames (FSTI BC before, FSTI CB A after) blank. TNT1 A 10 at the end is DRLA's
	// TNT1 A 6 plus those four tics.
	States
	{
	Use:
		TNT1 A 0;
		Fail;
	Kick:
		TNT1 A 2;
		TNT1 A 0 DD_KickStart();
		DFLG A 2;
		DFLG B 2;
		DFLG CD 1;
		TNT1 A 0 DD_KickHit(0);
		DFLG EFFEDCBA 1;
		TNT1 A 10;
		Stop;
	Shockwave:
		DFLG A 2;
		DFLG B 2;
		DFLG CD 1;
		TNT1 A 0 DD_KickHit(1);
		DFLG E 1 DD_KickWave();
		DFLG F 1;
		DFLG F 2 DD_KickWave();
		DFLG F 1 DD_KickWave();
		DFLG E 1;
		DFLG E 2 DD_KickWave();
		DFLG DCBA 1;
		TNT1 A 10;
		Stop;
	Sparta:
		DFLG A 2;
		DFLG B 2;
		DFLG CD 1;
		TNT1 A 0 DD_KickHit(2);
		DFLG EFFEDCBA 1;
		TNT1 A 10;
		Stop;
	}
}

// DRLA's kick puffs (RLKickPuff, RLNoGibKickPuff and their parent RLMeleePuff, Fist.txt), for games without DRLA.
class DoomerfallKickPuff : Actor
{
	Default
	{
		DamageType "Melee";
		PainType "MeleeKick";
		DeathType "MeleeKick";
		Species "Player";
		PainSound "doomerfall/kick/hit";
		AttackSound "doomerfall/kick/hit";
		ProjectileKickBack 500;
		+NOGRAVITY
		+PUFFONACTORS
		+NOBLOCKMAP
		+ALLOWPARTICLES
		+RANDOMIZE
		+THRUGHOST
		+PUFFGETSOWNER
		+HITTRACER
		+FORCEPAIN
		-MTHRUSPECIES
	}
	States
	{
	Spawn:
	XDeath:
		TNT1 A 0;
		Goto FleshImpact;
	Melee:
	Crash:
		TNT1 A 0;
		Goto SolidImpact;
	SolidImpact:
		TNT1 A 10 A_StartSound("doomerfall/kick/fistwall", 7, CHANF_DEFAULT, 1, 1.5);
		Stop;
	FleshImpact:
		TNT1 A 0 A_JumpIf(tracer && tracer.bNoBlood, "SolidImpact");
		TNT1 A 10 A_StartSound("doomerfall/kick/fisthit", 7, CHANF_DEFAULT, 1, 1.5);
		Stop;
	}
}

class DoomerfallNoGibKickPuff : DoomerfallKickPuff
{
	Default
	{
		+NOEXTREMEDEATH
	}
}
