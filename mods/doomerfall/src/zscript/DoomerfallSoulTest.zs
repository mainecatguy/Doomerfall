// Test only (tools/magic/souls.py): does nothing unless "+set dd_soultest 1". Soul Trap (goal magic 5), with Daggerfall's
// -dfsoultest arming "Test Soul Trap" (the nearest monster within 4 m, 20 s). Step 1: a ZombieMan (a DRLA mook with DRLA)
// 2 m ahead (tid 201) and another 8 m ahead (tid 202); the cast key; the test kills both. Only 201 is trapped.
// Steps 2-6 run once Daggerfall has equipped an empty Azura's Star (DFB_MAGIC_F_AZURAS_STAR), each with one untrapped
// ZombieMan at 1 health, and wait for the star to be empty again (Daggerfall's test empties it after each fill):
//   2 (tid 203) shot with the stock Pistol, 3 (tid 204) caught in the blast of a stock Rocket fired at the floor beside
//   it, 4 (tid 205) punched with the stock Fist: each fired by the weapon's own states (PlayerPawn.FireWeapon);
//   5 (tid 206) killed by another monster (tid 207); 6 (tid 208), which the player had targeted, dies with no source.
// The player is in god mode. Every killing blow's inflictor and source are logged (DFSOULTEST blow).
class DoomerfallSoulTest : StaticEventHandler
{
	int step, stepAt;
	Class<Weapon> wanted;
	Array<int> wantTid;
	Array<double> wantX, wantY;

	bool On()
	{
		let on = CVar.FindCVar("dd_soultest");
		return on && on.GetInt() == 1;
	}

	static bool StarFlag() { return (Actor.DD_SheetValue(205) & 0x2000) != 0; }

	override void WorldThingDamaged(WorldEvent e)
	{
		if (!On() || !e.Thing || e.Thing.health > 0 || e.Thing.tid < 201) return;
		DDLog.Debug(String.Format("DFSOULTEST blow tid %d inflictor %s source %s player %d explosion %d", e.Thing.tid,
			e.Inflictor ? e.Inflictor.GetClassName() : 'none', e.DamageSource ? e.DamageSource.GetClassName() : 'none', (e.DamageSource && e.DamageSource.player) ? 1 : 0, (e.DamageFlags & DMG_EXPLOSION) ? 1 : 0));
	}

	override void WorldTick()
	{
		if (!On() || !playeringame[consoleplayer] || Actor.DD_SheetValue(2) != 1) return;
		let mo = players[consoleplayer].mo;
		if (!mo) return;
		mo.player.cheats |= CF_GODMODE;
		if (step == 0 && level.maptime < 35 * 20) return;	// Daggerfall's test prepares first
		int t = level.maptime - stepAt;
		if (step == 0) { Next(mo); return; }
		if (step == 1)
		{
			if (t == 3) Adopt(mo);
			if (t == 35) EventHandler.SendNetworkEvent("df_cast");
			if (t == 70) Kill(mo, 202);	// the untrapped one first: Daggerfall's test equips the star once the gem fills
			if (t == 80) Kill(mo, 201);
			if (t >= 35 * 6 && StarFlag()) Next(mo);
			else if (t == 35 * 15) { DDLog.Debug("DFSOULTEST no star flag"); Next(mo); }
			return;
		}
		if (step > 6) return;
		if (t == 3) Adopt(mo);
		int tid = step < 6 ? step + 201 : 208;	// 207 is step 5's killer
		if (step <= 4 && t >= 50 && t < 35 * 5 && (t - 50) % 30 == 0 && Alive(tid))
		{
			if (step == 3) mo.pitch = atan(32. / (3 * DoomerfallRules.UnitsPerMetre));	// the floor 3 m ahead
			let w = mo.player.ReadyWeapon;
			DDLog.Debug(String.Format("DFSOULTEST fire %s at tid %d", w ? w.GetClassName() : 'none', tid));
			if (w && w.GetClass() == wanted) mo.FireWeapon(null);	// only once the switch to the test weapon is done
		}
		if (step == 5 && t == 50) Kill(mo, tid, level.CreateActorIterator(207).Next());
		if (step == 6 && t == 50)
		{
			let a = level.CreateActorIterator(tid).Next();
			if (a) a.target = mo;	// a stale target: the death below has no source
			Kill(mo, tid, null);
		}
		// Next once the star is empty again (a fill is followed by Daggerfall emptying it), after at least 4 s.
		if (t >= 35 * 4 && !Alive(tid) && StarFlag()) Next(mo);
		else if (t == 35 * 12) { DDLog.Debug(String.Format("DFSOULTEST step %d timed out, tid %d alive %d", step, tid, Alive(tid))); Next(mo); }
	}

	bool Alive(int tid)
	{
		let a = level.CreateActorIterator(tid).Next();
		return a && a.health > 0;
	}

	void Next(PlayerPawn mo)
	{
		wantTid.Clear(); wantX.Clear(); wantY.Clear();
		step++;
		stepAt = level.maptime;
		mo.pitch = 0;
		if (step > 6) { if (step == 7) DDLog.Debug("DFSOULTEST done"); return; }
		DDLog.Debug(String.Format("DFSOULTEST step %d star flag %d", step, StarFlag() ? 1 : 0));
		if (step == 1) { Place(mo, 2, 0, 201, "ZombieMan"); Place(mo, 8, 0, 202, "ZombieMan"); }
		else if (step == 2) { Arm(mo, "Pistol", "Clip"); Place(mo, 4, 0, 203, "ZombieMan"); }
		else if (step == 3) { Arm(mo, "RocketLauncher", "RocketAmmo"); Place(mo, 3, 1.6, 204, "ZombieMan"); }
		else if (step == 4) { Arm(mo, "Fist", ""); Place(mo, 1.5, 0, 205, "ZombieMan"); }
		else if (step == 5) { Place(mo, 3, 0, 206, "ZombieMan"); Place(mo, 3, -2, 207, "ZombieMan"); }
		else Place(mo, 3, 0, 208, "ZombieMan");
	}

	void Arm(PlayerPawn mo, Class<Weapon> cls, Class<Ammo> ammo)
	{
		if (ammo) mo.GiveInventory(ammo, 20);
		mo.GiveInventory(cls, 1);
		wanted = cls;
		mo.player.PendingWeapon = Weapon(mo.FindInventory(cls));
	}

	// metres ahead, and metres to the left.
	void Place(PlayerPawn mo, double metres, double left, int tid, Class<Actor> cls)
	{
		Vector2 at = mo.Vec2Angle(metres * DoomerfallRules.UnitsPerMetre, mo.angle) + Actor.AngleToVector(mo.angle + 90, left * DoomerfallRules.UnitsPerMetre);
		Actor.Spawn(cls, (at, mo.floorz), ALLOW_REPLACE);	// DRLA's replacement spawner makes the monster a tic later
		wantTid.Push(tid); wantX.Push(at.x); wantY.Push(at.y);
	}

	void Adopt(PlayerPawn mo)
	{
		for (int k = 0; k < wantTid.Size(); k++)
		{
			Actor a = null;
			double best = 96;
			let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
			Actor m;
			while (m = Actor(it.Next()))
			{
				if (!m.bIsMonster || m.health <= 0 || m.tid) continue;
				double d = (m.pos.xy - (wantX[k], wantY[k])).Length();
				if (d < best) { best = d; a = m; }
			}
			if (!a) { DDLog.Debug(String.Format("DFSOULTEST no monster for tid %d", wantTid[k])); continue; }
			a.ChangeTid(wantTid[k]);
			a.SetOrigin((wantX[k], wantY[k], a.pos.z), false);
			a.vel = (0, 0, 0);
			if (wantTid[k] >= 203) { a.health = 1; a.bNoTarget = true; a.bFriendly = false; a.speed = 0; }	// held still, never attacks
			else a.Deactivate(null);
			DDLog.Debug(String.Format("DFSOULTEST tid %d is %s '%s' value %d", wantTid[k], a.GetClassName(), a.GetTag(), DoomerfallSouls.SoulValue(a)));
		}
	}

	void Kill(PlayerPawn mo, int tid, Actor by = null)
	{
		let a = level.CreateActorIterator(tid).Next();
		if (!a || a.health <= 0) { DDLog.Debug(String.Format("DFSOULTEST tid %d gone", tid)); return; }
		if (tid <= 202) by = mo;
		let h = DoomerfallCrowdHold(a.FindInventory("DoomerfallCrowdHold"));
		DDLog.Debug(String.Format("DFSOULTEST kill tid %d by %s trapped %d", tid, by ? by.GetClassName() : 'none', h ? h.left[DoomerfallCrowdHold.SoulTrap] : 0));
		a.DamageMobj(by, by, a.health + 1000, 'None', DMG_FORCED);
	}
}
