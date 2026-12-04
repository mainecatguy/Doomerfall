version "4.10"

// Test harness for the Shotguns perks (tools/shotguns/shotguns_test.py). Not part of the game.
// For each rule set it asks the fake Daggerfall peer for that sheet ("SHOTTEST want <cfg>"), waits until Doom reads it,
// then for each sample gun:
//   fire sets (off, dmg, reload, reload100, p50, p100): 5 shots at a close target that never moves, logging each shot's hits,
//     damage and the tics from the shot until the gun is ready again; then, for a gun with a magazine, a reload from
//     an empty magazine, timed the same way.
//   knock sets (knock, knock100, collide): the player stands 64 units from a target that stands 40 units from a wall
//     (collide: a second target between it and the wall) and fires once; the harness logs how far the target moved,
//     whether it staggered and what it lost. Then the same with a 10x heavier target.
//   push sets: the same single shot with the target 600 units from the wall, logging how far it moved 80 tics later.
//     push, push100 (the knock and knock100 rules): the gun's kickback (Doom's own thrust per pellet) at 0, so the
//     perk's shove alone. base, base100 (the pellet bonus of 75 and 100, no knockback) and total, total100 (the same
//     with knockback) keep the kickback: total minus base is what the perk adds on top of Doom's pellet push.
//   collidebonus: collide with Daggerfall's damage bonus at -25%: the collision gets the bonus once (shotguns_test.py).
//   switch (damage rule; Plasma Shotgun only): the projectile pellets are slowed to a crawl as they spawn and another
//     gun is put up before they land; their hits must still get the Shotguns damage bonus (the shared shot tag).

class ShotTestWall : Actor // Damage only: never moves.
{
	Default { Health 1000000; Radius 20; Height 56; +SHOOTABLE +SOLID +NOBLOOD +DONTTHRUST +NOGRAVITY }
	States { Spawn: PLAY A -1; Stop; }
}

class ShotTestMonster : Actor
{
	Default { Health 1000000; Radius 20; Height 56; Mass 100; +SHOOTABLE +SOLID +NOBLOOD }
	States { Spawn: PLAY A -1; Stop; Pain: PLAY G 8; Goto Spawn; }
}

class ShotTestHeavy : ShotTestMonster { Default { Mass 1000; } }

class ShotPerkTest : EventHandler
{
	Array<String> cfgs;
	Array<String> guns;
	int cfg, gun, phase, wait, t, shot, fireTic, hits, lost, lost2, sub;
	bool painSeen;
	Weapon heldGun;
	Actor target, target2;
	Vector3 spot;
	double dirAngle;
	bool spotFound;

	override void OnRegister()
	{
		static const String c[] = { "off", "dmg", "reload", "reload100", "reloadheld", "p50", "p100", "knock", "knock100", "collide", "push", "push100", "base", "total", "base100", "total100", "knockfar", "knock100far", "switch", "collidebonus" }; // collidebonus last, so earlier cases keep their timing
		static const String g[] = { "Shotgun", "RLShotgun", "RLDoubleShotgun", "RLAssaultShotgun", "RLAutoshotgun", "RLPlasmaShotgun" };
		for (int i = 0; i < c.Size(); i++) cfgs.Push(c[i]);
		for (int i = 0; i < g.Size(); i++) { class<Actor> k = g[i]; if (k) guns.Push(g[i]); else Console.Printf("SHOTTEST absent %s", g[i]); }
	}

	static bool Want(int idx, int v) { return Actor.DD_SheetValue(idx) == v; }

	bool Arrived(String c)
	{
		int d = 0, r = 0, p = 0, k = 0, s = 0, o = 0;
		if (c == "dmg" || c == "switch") d = 7500;
		else if (c == "reload" || c == "reloadheld") r = 3500;
		else if (c == "reload100") r = 7000;
		else if (c == "p50") p = 5000;
		else if (c == "p100") p = 10000;
		else if (c == "knock" || c == "push") { k = 10000; s = 200; }
		else if (c == "knock100" || c == "push100") { p = 10000; k = 20000; s = 400; }
		else if (Collide(c)) { k = 10000; s = 200; o = 200; }
		else if (c == "knockfar") { k = 10000; s = 200; }
		else if (c == "knock100far") { p = 10000; k = 20000; s = 400; }
		else if (c == "base") p = 5000;
		else if (c == "base100") p = 10000;
		else if (c == "total") { p = 5000; k = 10000; s = 200; }
		else if (c == "total100") { p = 10000; k = 20000; s = 400; }
		if (c == "off" && Actor.DD_SheetValue(2) == -1) return true;
		return Want(167, d) && Want(168, r) && Want(169, p) && Want(170, k) && Want(171, s) && Want(172, o);
	}

	bool Collide(String c) { return c == "collide" || c == "collidebonus"; } // collidebonus: with Daggerfall's damage bonus -25%
	bool KnockSet(String c) { return c == "knock" || c == "knock100" || Collide(c) || FarSet(c) || PushSet(c); }
	// far sets: the knock sets with 100 units of free floor to the wall instead of 40.
	bool FarSet(String c) { return c == "knockfar" || c == "knock100far"; }
	// push sets: the same shot in the open, the target 600 units from the wall, to see how far a shove carries.
	bool PushSet(String c) { return NoKickSet(c) || c == "base" || c == "base100" || c == "total" || c == "total100"; }
	bool NoKickSet(String c) { return c == "push" || c == "push100"; }
	double Back() { return PushSet(cfgs[cfg]) ? 540 : FarSet(cfgs[cfg]) ? 60 : 0; }

	void Fill(PlayerInfo p, Weapon w)
	{
		if (w.AmmoType2) { p.mo.GiveInventory(w.AmmoType2, 1); let r = p.mo.FindInventory(w.AmmoType2); if (r) r.Amount = r.MaxAmount; }
		if (w.AmmoType1) { p.mo.GiveInventory(w.AmmoType1, 1); let m = p.mo.FindInventory(w.AmmoType1); if (m) m.Amount = w.AmmoType2 ? m.MaxAmount : 50; }
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (!e.DamageSource || !e.DamageSource.player) return;
		if (target && e.Thing == target) { hits++; lost += e.Damage; }
		if (target2 && e.Thing == target2 && !e.Inflictor) lost2 += e.Damage; // Collision damage only, not a stray pellet.
		let w = e.DamageSource.player.ReadyWeapon;
		if (target && e.Thing == target && phase == 21) Console.Printf("SHOTTEST heldhit %s tic=%d", w ? w.GetClassName() : 'None', level.maptime - fireTic);
	}

	// The switch case: slow the player's projectile pellets to a crawl as they spawn and put another gun up.
	override void WorldThingSpawned(WorldEvent e)
	{
		let a = e.Thing;
		PlayerInfo p = players[consoleplayer];
		if (phase != 21 || !a || !a.bMissile || a.target != p.mo) return;
		a.vel *= 0.006; // about 0.3 units per tic: lands well after the gun's 25-tic shot and its lowering
		Console.Printf("SHOTTEST slowed %s speed %.2f", a.GetClassName(), a.vel.Length());
		if (p.PendingWeapon != WP_NOCHANGE) return;
		for (let i = p.mo.Inv; i; i = i.Inv)
		{
			let w = Weapon(i);
			if (w && w != p.ReadyWeapon && guns.Find(w.GetClassName()) == guns.Size()) { p.PendingWeapon = w; Console.Printf("SHOTTEST switch to %s", w.GetClassName()); break; }
		}
	}

	// A spot 124 units from a one-sided wall with a clear line to it, from the start: the player stands there facing the
	// wall; targets go 64 units ahead.
	void FindSpot(Actor mo)
	{
		for (int a = 0; a < 360 && !spotFound; a += 45)
		{
			FLineTraceData d;
			if (!mo.LineTrace(a, 1500, 0, TRF_THRUACTORS, 8, 0, 0, d) || d.HitType != TRACE_HitWall || !d.HitLine) continue;
			if (d.Distance < 500 || (d.HitLine.flags & Line.ML_TWOSIDED)) continue;
			Vector2 back = Actor.AngleToVector(a, d.Distance - 124);
			Vector2 xy = mo.pos.XY + back;
			spot = (xy.X, xy.Y, level.PointInSector(xy).floorplane.ZatPoint(xy));
			dirAngle = a;
			spotFound = true;
			Console.Printf("SHOTTEST spot angle %d wall %.0f", a, d.Distance);
		}
	}

	Actor Place(class<Actor> k, double dist)
	{
		Vector2 xy = spot.XY + Actor.AngleToVector(dirAngle, dist - Back());
		return Actor.Spawn(k, (xy.X, xy.Y, level.PointInSector(xy).floorplane.ZatPoint(xy)));
	}

	override void WorldTick()
	{
		PerkRuleFeed.Sync();
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 20) return;
		if (!spotFound) { FindSpot(mo); if (!spotFound) { Console.Printf("SHOTTEST nospot"); Console.Printf("SHOTTEST done"); spotFound = true; cfg = 99; } }
		if (cfg > 0 && Actor.DD_SheetValue(2) != 1) cfg = cfgs.Size(); // No Daggerfall character: only "off" runs.
		if (cfg >= cfgs.Size()) { if (phase != 99) { phase = 99; Console.Printf("SHOTTEST done"); } return; }
		String c = cfgs[cfg];
		p.attackdown = false;
		switch (phase)
		{
		case 0:
			Console.Printf("SHOTTEST want %s", c);
			phase = 1; wait = 0;
			break;
		case 1:
			if (Arrived(c)) { gun = 0; phase = 2; }
			else if (++wait > 350) { Console.Printf("SHOTTEST timeout sheet %s", c); cfg++; phase = 0; }
			break;
		case 2: // select the gun
		{
			if (gun >= guns.Size()) { cfg++; phase = 0; break; }
			if (c == "switch" && guns[gun] != "RLPlasmaShotgun") { gun++; break; }
			class<Weapon> k = guns[gun];
			mo.GiveInventory(k, 1);
			heldGun = Weapon(mo.FindInventory(k));
			p.PendingWeapon = heldGun;
			phase = 3; wait = 0; sub = 0;
			break;
		}
		case 3: // ready: set up the case
			if (p.ReadyWeapon == heldGun && (p.WeaponState & WF_WEAPONREADY))
			{
				Fill(p, heldGun);
				// push, push100: no Doom pellet thrust (the weapon's kickback), so the slide is the perk's shove alone.
				heldGun.Kickback = NoKickSet(c) ? 0 : GetDefaultByType(heldGun.GetClass()).Kickback;
				Vector2 at = spot.XY - Actor.AngleToVector(dirAngle, Back());
				mo.SetOrigin((at.X, at.Y, level.PointInSector(at).floorplane.ZatPoint(at)), false); mo.vel = (0, 0, 0); mo.angle = dirAngle; mo.pitch = 0;
				int first, second;
				[first, second] = DoomerfallWeaponCategory.Both(heldGun);
				Console.Printf("SHOTTEST case %s %s cat=%s slot=%d sub=%d", c, guns[gun], DoomerfallWeaponCategory.Label(first), DoomerfallWeaponCategory.SkillSlotOf(heldGun), sub);
				if (c == "switch") { target = Place("ShotTestWall", 64); phase = 20; }
				else if (KnockSet(c))
				{
					target = Place(sub ? "ShotTestHeavy" : "ShotTestMonster", 64);
					if (Collide(c)) target2 = Place("ShotTestMonster", 114);
					phase = 10;
				}
				else { target = Place("ShotTestWall", 64); phase = 4; }
				shot = 0; t = 0; fireTic = -1; hits = lost = lost2 = 0; painSeen = false;
			}
			else if (++wait > 175) { Console.Printf("SHOTTEST noselect %s %s", c, guns[gun]); gun++; phase = 2; }
			break;
		case 4: // fire sets: 5 shots
			// reloadheld: the reload key is held through every shot's recovery, which must not shorten it.
			if (c == "reloadheld" && fireTic >= 0 && !(p.WeaponState & WF_WEAPONREADY)) p.cmd.buttons |= BT_RELOAD;
			if (fireTic >= 0 && (p.WeaponState & WF_WEAPONREADY))
			{
				Console.Printf("SHOTTEST shot %s %s n=%d hits=%d lost=%d cycle=%d", c, guns[gun], shot, hits, lost, level.maptime - fireTic);
				fireTic = -1;
				if (shot >= 5) { phase = 6; break; }
			}
			if (fireTic < 0 && (p.WeaponState & WF_WEAPONREADY))
			{
				Fill(p, heldGun);
				hits = 0; lost = 0;
				Console.Printf("SHOTTEST fire tic=%d", level.maptime);
				mo.FireWeapon(null);
				fireTic = level.maptime; shot++;
			}
			else if (fireTic >= 0 && level.maptime - fireTic > 300) { Console.Printf("SHOTTEST stuck %s %s", c, guns[gun]); phase = 6; }
			break;
		case 6: // reload from an empty magazine (guns with one)
			if (!heldGun.AmmoType2) { phase = 8; break; }
			if (fireTic < 0)
			{
				let m = mo.FindInventory(heldGun.AmmoType1);
				if (m) m.Amount = 0;
				Console.Printf("SHOTTEST reloadstart tic=%d", level.maptime);
				mo.FireWeapon(null); // An empty magazine sends DRLA's Fire to its Reload.
				fireTic = level.maptime;
			}
			else if (level.maptime > fireTic && (p.WeaponState & WF_WEAPONREADY))
			{
				let m = mo.FindInventory(heldGun.AmmoType1);
				Console.Printf("SHOTTEST reload %s %s tics=%d mag=%d", c, guns[gun], level.maptime - fireTic, m ? m.Amount : -1);
				phase = 8;
			}
			else if (level.maptime - fireTic > 300) { Console.Printf("SHOTTEST stuck reload %s %s", c, guns[gun]); phase = 8; }
			break;
		case 8:
			Console.Printf("SHOTTEST end %s %s", c, guns[gun]);
			if (target) target.Destroy();
			if (target2) target2.Destroy();
			gun++; phase = 2;
			break;
		case 20: // switch: one shot
			if (p.WeaponState & WF_WEAPONREADY)
			{
				Console.Printf("SHOTTEST fire tic=%d", level.maptime);
				phase = 21; // before firing: the spawn event slows the shots
				mo.FireWeapon(null);
				fireTic = level.maptime;
			}
			break;
		case 21:
			if (level.maptime - fireTic >= 200)
			{
				Console.Printf("SHOTTEST switchres hits=%d lost=%d held=%s", hits, lost, p.ReadyWeapon ? p.ReadyWeapon.GetClassName() : 'None');
				phase = 8;
			}
			break;
		case 10: // knock sets: one shot
			if (p.WeaponState & WF_WEAPONREADY)
			{
				Console.Printf("SHOTTEST fire tic=%d", level.maptime);
				spotStart = target.pos;
				mo.FireWeapon(null);
				fireTic = level.maptime;
				phase = 11;
			}
			break;
		case 11:
			if (target.InStateSequence(target.CurState, target.FindState("Pain"))) painSeen = true;
			if (level.maptime - fireTic >= (PushSet(c) ? 80 : 45))
			{
				// Outgoing damage boosts on the player right now (items' ModifyDamage), as a collision with no
				// inflictor would see them: the harness reports them instead of expecting the bare amount.
				if (Collide(c) && target2)
				{
					for (let i = mo.Inv; i; i = i.Inv)
					{
						int nd = 1000;
						i.ModifyDamage(1000, 'None', nd, false, null, target2, DMG_THRUSTLESS);
						if (nd != 1000) Console.Printf("SHOTTEST boostitem %s 1000 -> %d", i.GetClassName(), nd);
					}
					Console.Printf("SHOTTEST boost %d", mo.GetModifiedDamage('None', 1000, false, null, target2, DMG_THRUSTLESS));
				}
				Console.Printf("SHOTTEST knock %s %s sub=%d moved=%.1f pain=%d hits=%d lost=%d lost2=%d", c, guns[gun], sub, (target.pos.XY - spotStart.XY).Length(), painSeen, hits, lost, lost2);
				target.Destroy(); if (target2) target2.Destroy();
				if (++sub < 2 && !PushSet(c)) { phase = 3; wait = 0; } else { gun++; phase = 2; }
			}
			break;
		}
	}
	Vector3 spotStart;
}

// Daggerfall sends the character sheet and Doom applies the rules (DoomerfallRules.zs), so a real character's perk rules
// come from its skill. This test's fake Daggerfall instead writes a hand-picked rule set in the sheet's reserved perk
// slots (155-180, in DoomerfallRules order); this hands that set to Doom's rules each tic, before the playsim uses them.
class PerkRuleFeed play
{
	static void Sync()
	{
		let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		if (!r) return;
		r.testRules = Actor.DD_SheetValue(2) == 1; // no Daggerfall character: the rules read off, as in a real game
		for (int i = 0; i < DoomerfallRules.RuleCount; i++) r.testRule[i] = max(0, Actor.DD_SheetValue(155 + i));
	}
}
