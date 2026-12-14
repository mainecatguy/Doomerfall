version "4.10"

// Test harness for "a projectile keeps the damage bonus of the gun and ammo that fired it" (DoomerfallShotTag.bonusBp,
// DD_BridgeDamageBonus in UZDoom/src/dd_bridge.cpp), driven by tools/projectiletag/kept_bonus_test.py. Not part of the
// game.
//
// Each case: the fake Daggerfall peer publishes the fire bonus (Daggerfall's bonus for the gun in hand and its loaded
// ammo); the rocket gun fires and its rocket is held still. Then the peer publishes the hit bonus and the player
// switches to another gun (or, in a "same" case, nothing changes). The rocket is let go at a target: its direct hit, its
// explosion and a blast it spawns as it dies (a child carrying its tag) each log the damage the target took.

class KBTarget : Actor
{
	Default
	{
		Health 1000000;
		Radius 20;
		Height 56;
		+SHOOTABLE
		+SOLID
		+DONTTHRUST
		+NOGRAVITY
		+NOBLOOD
	}
	States { Spawn: PLAY A -1; Stop; }
}

class KBRocketGun : Weapon
{
	Default { Weapon.SelectionOrder 9000; Weapon.AmmoUse 0; +WEAPON.AMMO_OPTIONAL +WEAPON.NOAUTOFIRE }
	States
	{
	Ready: MISG A 1 A_WeaponReady; Loop;
	Deselect: MISG A 1 A_Lower(12); Loop;
	Select: MISG A 1 A_Raise(12); Loop;
	Fire: MISG B 8 A_FireProjectile("KBRocket"); MISG B 6; Goto Ready;
	}
}

// A rocket with fixed damage: 20 on a direct hit, A_Explode(40, 128) where it bursts, and a blast it spawns as it dies.
class KBRocket : Actor
{
	Default { Projectile; Radius 6; Height 8; Speed 15; DamageFunction 20; }
	States
	{
	Spawn: MISL A -1 Bright; Stop;
	Death:
		MISL B 0 A_SpawnItemEx("KBBlast", 0, 0, 0, 0, 0, 0, 0, SXF_NOCHECKPOSITION | SXF_TRANSFERPOINTERS);
		MISL B 8 Bright A_Explode(40, 128);
		MISL CD 6 Bright;
		Stop;
	}
}

// The rocket's child: not a missile, so it only carries the tag because the rocket spawned it.
class KBBlast : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY }
	States { Spawn: TNT1 A 3; TNT1 A 2 A_Explode(30, 128); Stop; }
}

class KeptBonusTest : EventHandler
{
	// label, rocket gun, bonus when fired, bonus when it hits, gun switched to before it hits ("" for none)
	Array<String> label, gun, other;
	Array<int> fireBp, hitBp;
	Array<Actor> frozen;
	Actor target;
	int cur, phase, t, wait;
	bool freezing, asked;
	Vector3 start;

	void Add(String l, String g, int f, int h, String o)
	{
		label.Push(l); gun.Push(g); fireBp.Push(f); hitBp.Push(h); other.Push(o);
	}

	override void OnRegister()
	{
		// An Ebony-loaded rocket (+50%), then a pistol with +10%; a Daedric launcher (+60%), then an Iron pistol (-5%);
		// an Iron launcher (-10%), then a Daedric pistol (+70%); and each without any switch, which is today's behaviour.
		// The hit bonuses are never a fire bonus, so the engine's log shows which one it used.
		Add("keep", "KBRocketGun", 5000, 1000, "Pistol");
		Add("same", "KBRocketGun", 5000, 5000, "");
		Add("zero", "KBRocketGun", 0, 0, "");
		Add("gunmat", "KBRocketGun", 6000, -500, "Pistol");
		Add("gunmatsame", "KBRocketGun", 6000, 6000, "");
		Add("iron", "KBRocketGun", -1000, 7000, "Pistol");
		Add("ironsame", "KBRocketGun", -1000, -1000, "");
		String n = "RLRocketLauncher";
		class<Actor> k = n;
		if (k)
		{
			Add("drlakeep", "RLRocketLauncher", 5000, 1000, "RLPistol");
			Add("drlairon", "RLRocketLauncher", -1000, 7000, "RLPistol");
		}
	}

	String Held()
	{
		let p = players[consoleplayer];
		return p.ReadyWeapon ? p.ReadyWeapon.GetClassName() : 'None';
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		let m = e.Thing;
		if (!freezing || !m || !(m.bMissile || m.default.bMissile) || m is "Inventory" || m.bIsMonster || m.player) return;
		let tag = DoomerfallShots.Tag(m); // tag it now if the tagger has not yet; safe to repeat
		if (!tag || !tag.gun || tag.gun.GetClassName() != gun[cur] || tag.generation != 0) return;
		frozen.Push(m);
		m.vel = (0, 0, 0);
		m.bNoGravity = true;
		Console.Printf("KBTEST fired %s kept=%d bp=%d", m.GetClassName(), tag.bonusKept, tag.bonusBp);
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (!e.Thing || e.Thing != target) return;
		Console.Printf("KBTEST hit case=%s inf=%s dmg=%d bp=%d live=%d held=%s", label[cur], e.Inflictor ? e.Inflictor.GetClassName() : 'None',
			e.Damage, DoomerfallShots.BonusBp(e.Inflictor), Actor.DD_DamageBonusBp(), Held());
	}

	// Selects gun k; true once it is up and ready.
	bool Hold(PlayerInfo p, String k)
	{
		class<Weapon> c = k;
		p.mo.GiveInventory(c, 1);
		let w = Weapon(p.mo.FindInventory(c));
		if (!w) { Console.Printf("KBTEST nogun %s", k); return false; }
		Class<Ammo> types[2] = { w.AmmoType1, w.AmmoType2 };
		for (int i = 0; i < 2; i++)
		{
			if (!types[i]) continue;
			p.mo.GiveInventory(types[i], 1);
			let a = p.mo.FindInventory(types[i]);
			if (a) a.Amount = max(a.MaxAmount, 50);
		}
		if (p.ReadyWeapon != w) { p.PendingWeapon = w; return false; }
		return (p.WeaponState & WF_WEAPONREADY) != 0;
	}

	// Asks the peer for this bonus once; true once Doom sees it.
	bool Bonus(int bp)
	{
		if (!asked) { Console.Printf("KBTEST setbp %d", bp); asked = true; }
		if (Actor.DD_DamageBonusBp() != bp) return false;
		asked = false;
		return true;
	}

	void EndCase()
	{
		for (int i = 0; i < frozen.Size(); i++) if (frozen[i]) frozen[i].Destroy();
		frozen.Clear();
		if (target) target.Destroy();
		Console.Printf("KBTEST end %s", label[cur]);
		cur++; phase = 0; t = 0; wait = 0; asked = false; freezing = false;
	}

	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 20) return;
		p.cheats |= CF_GODMODE;
		if (Actor.DD_SheetValue(2) != 1) { if (++wait > 700) { Console.Printf("KBTEST nosheet"); Console.Printf("AUTOTEST done"); wait = -100000; } return; }
		if (cur >= label.Size()) { if (phase != 99) { phase = 99; Console.Printf("AUTOTEST done"); } return; }
		if (++wait > 1500) { Console.Printf("KBTEST stuck %s phase %d", label[cur], phase); EndCase(); return; }
		switch (phase)
		{
		case 0: // the fire bonus published, the rocket gun up: fire and hold the rocket
			if (!Bonus(fireBp[cur])) { Hold(p, gun[cur]); break; }
			if (!Hold(p, gun[cur])) break;
			if (start == (0, 0, 0)) start = mo.pos;
			mo.SetOrigin(start, false); mo.vel = (0, 0, 0); mo.angle = 0; mo.pitch = 0;
			Console.Printf("KBTEST case %s gun %s fire %d hit %d switch %s", label[cur], gun[cur], fireBp[cur], hitBp[cur], other[cur]);
			freezing = true; phase = 1; t = 0;
			break;
		case 1:
			if (!frozen.Size())
			{
				p.attackdown = true;
				if (p.WeaponState & WF_WEAPONREADY) mo.FireWeapon(null);
				if (++t > 120) { Console.Printf("KBTEST noshot %s", label[cur]); EndCase(); }
				break;
			}
			p.attackdown = false;
			freezing = false;
			for (int i = 0; i < frozen.Size(); i++) if (frozen[i]) frozen[i].SetOrigin(mo.Vec3Offset(-200, 0, 32), false); // out of the way
			phase = 2; t = 0;
			break;
		case 2: // the hit bonus published and the other gun up, while the rocket waits
			if (!Bonus(hitBp[cur])) break;
			if (other[cur] != "" && !Hold(p, other[cur])) break;
			if (++t < 10) break; // a few tics more of the new bonus
			target = Actor.Spawn("KBTarget", mo.Vec3Offset(100, 0, 0));
			for (int i = 0; i < frozen.Size(); i++)
			{
				if (!frozen[i]) continue;
				frozen[i].SetOrigin(mo.Vec3Offset(50, 0, 32), false);
				frozen[i].bNoGravity = frozen[i].default.bNoGravity;
				frozen[i].vel = (max(frozen[i].Speed, 10), 0, 0);
			}
			Console.Printf("KBTEST release %d held=%s live=%d", frozen.Size(), Held(), Actor.DD_DamageBonusBp());
			phase = 3; t = 0;
			break;
		case 3:
			if (++t >= 70) EndCase();
			break;
		}
	}
}
