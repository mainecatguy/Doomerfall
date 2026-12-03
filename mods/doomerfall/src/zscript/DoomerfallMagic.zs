// Magic on the player (goal magic 1). Daggerfall owns spells: its spellbook, magicka, skill rolls and every effect run
// on its own player (DoomerfallMagic.cs). Doom sends the cast key ("netevent df_cast", Doomerfall Controls) and plays
// the cast; it mirrors the effects that change how Doom plays, read each tic from Daggerfall's character sheet:
//   DFB_SHEET_SPELL_CASTS (203) rises: the cast's flash and sound, by the spell's element (204);
//   DFB_SHEET_MAGIC_FLAGS (205):
//     Levitate: Doom flight, at DFB_SHEET_LEVITATE_SPEED_BP (206) of the player's current speed, as Daggerfall flies
//       at that share of its walking speed (owner, 2026-11-27);
//     Slowfall: the fall stops speeding up at Daggerfall's slow-fall speed (its fall damage rule is DoomerfallJump's);
//     Invisibility, Chameleon and Shadow, Normal: monsters aim badly (Doom's shadow flag); the player's first hit on a
//       monster ends them, as Daggerfall's own attacks do ("dfm_hit", DFB_MAGIC_HIT);
//     the same, True: monsters cannot target the player, and those chasing them lose them (owner, 2026-11-25);
//     Light and Mage Light: a light on the player;
//     Free Action: Doom's player freezes (PROP_FROZEN) are lifted;
//     Water Breathing: the air supply never runs out. Water Walking is DoomerfallSwim's (dd_bridge.cpp).
//   Jumping (207) is DoomerfallJump's; Shield's pool (208, 209) is drawn by DoomerfallHud.
// Nothing here runs without a valid Daggerfall sheet, so Doom maps and Doom-only games are unchanged.

class DoomerfallMagicEffects : Inventory
{
	const SheetValid = 2;
	const SheetCasts = 203;
	const SheetElement = 204;
	const SheetFlags = 205;
	const SheetFlySpeed = 206;
	const FLevitate = 0x1;
	const FSlowfall = 0x2;
	const FConcealNormal = 0x4;
	const FConcealTrue = 0x8;
	const FLight = 0x10;
	const FMageLight = 0x20;
	const FFreeAction = 0x40;
	const FWaterBreathing = 0x80;
	const SlowFallSpeed = 1.5;   // map units a tic: Daggerfall's slow fall, about 1.75 m/s at 60 fps, 30 units a metre

	int casts, flags, hitTic;
	bool castsKnown, flying, shadowed, neverTarget, lit, magelit;

	Default
	{
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
		Inventory.MaxAmount 1;
	}

	override double GetSpeedFactor()
	{
		if (!flying) return 1;
		int bp = Actor.DD_SheetValue(SheetFlySpeed);
		return bp > 0 ? bp / 10000.0 : 1;
	}

	// Once per tic.
	void Update(PlayerInfo p, PlayerPawn mo)
	{
		bool valid = Actor.DD_SheetValue(SheetValid) == 1;
		flags = valid ? Actor.DD_SheetValue(SheetFlags) : 0;
		if (valid) PlayCasts(mo);

		bool fly = (flags & FLevitate) != 0;
		if (fly != flying)
		{
			DDLog.Debug(String.Format("DFMAGIC levitate %s speed %d", fly ? "start" : "stop", Actor.DD_SheetValue(SheetFlySpeed)));
			if (fly) { mo.bFly = true; mo.bNoGravity = true; }
			else if (!mo.FindInventory("PowerFlight")) { mo.bFly = false; mo.bNoGravity = false; }
			flying = fly;
		}
		if ((flags & FSlowfall) && !flying && mo.vel.z < -SlowFallSpeed) mo.vel.z = -SlowFallSpeed;

		bool shadow = (flags & (FConcealNormal | FConcealTrue)) != 0;
		if (shadow != shadowed)
		{
			if (shadow) mo.bShadow = true;
			else if (!mo.FindInventory("PowerInvisibility")) mo.bShadow = false;
			shadowed = shadow;
		}
		bool hidden = (flags & FConcealTrue) != 0;
		if (hidden != neverTarget)
		{
			DDLog.Debug(String.Format("DFMAGIC true concealment %s", hidden ? "start" : "stop"));
			mo.bNeverTarget = hidden;
			neverTarget = hidden;
		}
		if (hidden && level.maptime % 8 == 0) LoseChasers(mo);

		SetLight(mo, (flags & FLight) != 0, "DoomerfallSpellLight", lit, Color(255, 236, 200), 280);
		lit = (flags & FLight) != 0;
		SetLight(mo, (flags & FMageLight) != 0, "DoomerfallMageLight", magelit, Color(180, 200, 255), 360);
		magelit = (flags & FMageLight) != 0;

		if ((flags & FFreeAction) && (p.cheats & CF_FROZEN)) p.cheats &= ~CF_FROZEN;
		if ((flags & FWaterBreathing) && mo.waterlevel >= 3) p.air_finished = level.maptime + 10 * TICRATE;
	}

	void SetLight(PlayerPawn mo, bool on, Name id, bool was, Color c, int radius)
	{
		if (on && !was)
		{
			mo.A_AttachLight(id, DynamicLight.PointLight, c, radius, 0, 0, (0, 0, mo.Height * 0.75));
			DDLog.Debug(String.Format("DFMAGIC light attached %s", id));
		}
		else if (!on && was)
		{
			mo.A_RemoveLight(id);
			DDLog.Debug(String.Format("DFMAGIC light removed %s", id));
		}
	}

	void PlayCasts(PlayerPawn mo)
	{
		int now = Actor.DD_SheetValue(SheetCasts);
		if (!castsKnown || now < casts) { casts = now; castsKnown = true; return; }
		if (now == casts) return;
		casts = now;
		int element = Actor.DD_SheetValue(SheetElement);
		Color c = Color(160, 120, 200, 255); // magic
		Sound snd = "misc/spawn";
		if (element == 1) { c = Color(160, 255, 110, 30); snd = "imp/attack"; }
		else if (element == 2) c = Color(160, 150, 210, 255);
		else if (element == 4) c = Color(160, 80, 220, 60);
		else if (element == 8) { c = Color(160, 230, 230, 120); snd = "weapons/plasmaf"; }
		mo.A_StartSound(snd, CHAN_AUTO);
		mo.A_SetBlend(c, 0.35, 12);
		DDLog.Debug(String.Format("DFMAGIC cast %d element %d", casts, element));
	}

	// True concealment: no monster may keep the player as its target.
	static void LoseChasers(PlayerPawn mo)
	{
		let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
		Actor a;
		while (a = Actor(it.Next()))
			if (a.bIsMonster && a.target == mo) { a.target = null; a.lastheard = null; }
	}
}

class DoomerfallMagic : EventHandler
{
	override void WorldTick()
	{
		if (Actor.DD_SheetValue(DoomerfallMagicEffects.SheetValid) != 1 || !playeringame[consoleplayer]) return;
		let mo = players[consoleplayer].mo;
		if (!mo) return;
		let fx = DoomerfallMagicEffects(mo.FindInventory("DoomerfallMagicEffects"));
		if (!fx)
		{
			mo.GiveInventory("DoomerfallMagicEffects", 1);
			fx = DoomerfallMagicEffects(mo.FindInventory("DoomerfallMagicEffects"));
		}
		if (fx) fx.Update(players[consoleplayer], mo);
	}

	// Daggerfall's own attacks end Normal concealment when they hurt (WeaponManager); the player's Doom attacks do too.
	override void WorldThingDamaged(WorldEvent e)
	{
		if (!e.DamageSource || !e.DamageSource.player || !e.Thing || !e.Thing.bIsMonster || e.Damage <= 0) return;
		let fx = DoomerfallMagicEffects(e.DamageSource.FindInventory("DoomerfallMagicEffects"));
		if (!fx || !(fx.flags & DoomerfallMagicEffects.FConcealNormal) || level.maptime - fx.hitTic < TICRATE) return;
		fx.hitTic = level.maptime;
		EventHandler.SendNetworkEvent("dfm_hit");
	}
}
