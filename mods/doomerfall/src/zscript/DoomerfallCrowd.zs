// Spells on enemies (goal magic 6; owner design gamedesign/decisions/20261205-crowd-control-spells-owner.md). Daggerfall
// owns the spell: its spellmaker numbers, the magicka and the school skills (DoomerfallMagic.cs, DoomerfallCrowdSpells.cs).
// Each cast lands on the character sheet (DFB_SHEET_CROWD_*): for Paralyze, Ranged Attack Suppression (Silence), Pacify
// and Charm (Turncoat), the X nearest monsters within Z metres are affected for Y seconds. No Chance roll and no saving
// throw. A range spell flies from the player and centers where it hits; a caster spell centers on the player; a touch
// spell centers on the monster touched, or at touch reach in front of the player (DoomerfallTouch.zs).
// - Big monsters (a pack's leader, and Doom's bosses) get half the seconds; titans and quests' foes are immune
//   (Actor.DD_SpellRank, UZDoom/src/dd_spellrank.cpp). Immune monsters do not use up one of the X.
// - Paralyze: holds still on its current frame, cannot attack; it takes damage, and damage does not end it.
// - Silence: no ranged attacks: its missiles are removed, its missile state is left for its chase, and damage it deals
//   from beyond melee reach (hitscans from custom states) is zero.
// - Pacify: stands and idles with no target; the player's hit ends it for that monster only.
// - Charm: hunts the nearest other monster (its pack), as another species so its shots hurt its own kind; the player's
//   damage ends it, its pack's does not.
// Detect Enemy, Treasure and Magic (DFB_SHEET_MAGIC_FLAGS) put marks on the automap within 40 m of the player.
// Nothing here runs without a valid Daggerfall sheet, so Doom maps and Doom-only games are unchanged.

class DoomerfallCrowdHold : Inventory
{
	const Paralyze = 0;
	const Silence = 1;
	const Pacify = 2;
	const Charm = 3;
	const SoulTrap = 4;	// goal magic 5: no behaviour here; its death sends the soul (DoomerfallSouls.zs)
	const Effects = 5;
	const FullSplash = 1 << 20;	// SplashDistance's damage: fine enough steps of distance

	int left[5];		// tics left on each effect (Effects), 0 for off
	int begun[5];		// level.maptime it started
	Actor caster;
	State frozen;		// Paralyze: the frame it is held on
	Vector2 spot;		// Paralyze: where it is held (damage thrust does not move it)
	State shown;		// Pacify: the idle frame it last set
	int wait;			// tics left on that frame
	Name species;		// Charm: its own species, given back at the end
	int retarget;
	bool done;

	Default
	{
		Inventory.MaxAmount 1;
		+Inventory.UNDROPPABLE
		+Inventory.UNTOSSABLE
		+Inventory.UNCLEARABLE
	}

	static String EffectName(int effect)
	{
		static const String names[] = { "paralyze", "silence", "pacify", "charm", "soultrap" };
		return names[clamp(effect, 0, Effects - 1)];
	}

	// 2 immune, 1 half the seconds, 0 otherwise.
	static int Rank(Actor a)
	{
		if (a.CountInv("DoomerfallCrowdTestRank")) return 2;	// test only (DoomerfallCrowdTest.zs): a stand-in titan
		int r = a.DD_SpellRank();
		return r == 0 && a.bBoss ? 1 : r;
	}

	static bool Eligible(Actor a, Actor caster)
	{
		return a && a.bIsMonster && a.health > 0 && !a.player && a != caster && !a.bFriendly && !a.FindInventory("DoomerfallCalm");
	}

	// One effect of a cast: the X nearest monsters that Doom's splash damage from the center with the spell's radius
	// would reach (owner, 2026-12-09): P_RadiusAttack's distance (GetRadiusDamage: square, to the monster's edge) and
	// its sight check, so walls and closed doors stop it.
	static int Cast(Actor caster, Vector3 center, int effect, int enemies, int seconds, int radius)
	{
		double r = radius * DoomerfallRules.UnitsPerMetre;
		let spot = Actor.Spawn("DoomerfallCrowdSpot", center);
		if (!spot) return 0;
		Array<Actor> found;
		Array<double> dist;
		int immune = 0;
		let it = BlockThingsIterator.CreateFromPos(center.x, center.y, center.z - r, 2 * r, r, false);
		while (it.Next())
		{
			let a = it.thing;
			if (!Eligible(a, caster) || !(a.bShootable || a.bVulnerable) || found.Find(a) < found.Size()) continue;
			double d = SplashDistance(spot, a, r);
			if (d < 0) continue;
			if (!a.CheckSight(spot, SF_IGNOREVISIBILITY | SF_IGNOREWATERBOUNDARY))
			{
				DDLog.Debug(String.Format("DFCC unseen %s %s tid %d dist %.0f", EffectName(effect), a.GetClassName(), a.tid, d));
				continue;
			}
			if (effect != SoulTrap && Rank(a) == 2)	// Soul Trap takes any monster's soul, as Daggerfall's does
			{
				immune++;
				DDLog.Debug(String.Format("DFCC immune %s %s tid %d dist %.0f", EffectName(effect), a.GetClassName(), a.tid, d));
				continue;
			}
			int i = dist.Size();
			while (i > 0 && dist[i - 1] > d) i--;
			found.Insert(i, a);
			dist.Insert(i, d);
		}
		spot.Destroy();
		int n = min(enemies, found.Size());
		DDLog.Debug(String.Format("DFCC cast %s enemies %d seconds %d radius %d at %.0f,%.0f,%.0f: %d in range, %d affected, %d immune",
			EffectName(effect), enemies, seconds, radius, center.x, center.y, center.z, found.Size(), n, immune));
		for (int i = 0; i < n; i++)
		{
			int tics = seconds * TICRATE;
			if (effect != SoulTrap && Rank(found[i]) == 1) tics /= 2;
			Start(found[i], effect, tics, caster, dist[i]);
		}
		return n;
	}

	// Doom's splash distance from the spot to the monster, from the engine's own falloff (Actor.GetRadiusDamage, as
	// P_RadiusAttack measures it, barrels' and brains' old way included), or -1 when out of reach.
	static double SplashDistance(Actor spot, Actor a, double r)
	{
		int points = spot.GetRadiusDamage(a, FullSplash, r, 0, a.bOldRadiusDmg);
		return points > 0 ? r * (1. - double(points) / FullSplash) : -1;
	}

	static void Start(Actor a, int effect, int tics, Actor caster, double d)
	{
		let h = DoomerfallCrowdHold(a.FindInventory("DoomerfallCrowdHold"));
		if (!h)
		{
			a.GiveInventory("DoomerfallCrowdHold", 1);
			h = DoomerfallCrowdHold(a.FindInventory("DoomerfallCrowdHold"));
		}
		if (!h) return;
		bool was = h.left[effect] > 0;
		h.left[effect] = max(h.left[effect], tics);
		h.caster = caster;
		h.done = false;
		if (!was) h.Begin(effect);
		DDLog.Debug(String.Format("DFCC start %s %s tid %d tics %d dist %.0f rank %d", EffectName(effect), a.GetClassName(), a.tid, h.left[effect], d, Rank(a)));
	}

	void Begin(int effect)
	{
		begun[effect] = level.maptime;
		if (effect == Paralyze) { frozen = owner.CurState; spot = owner.pos.xy; }
		else if (effect == Pacify) { shown = null; owner.target = null; }
		else if (effect == Charm)
		{
			species = owner.Species;
			owner.Species = 'DoomerfallTurncoat';
			owner.target = null;
			retarget = 0;
		}
	}

	void Finish(int effect, String reason)
	{
		if (left[effect] <= 0 && reason != "time") return;
		left[effect] = 0;
		DDLog.Debug(String.Format("DFCC end %s %s tid %d after %d reason %s", EffectName(effect), owner.GetClassName(), owner.tid, level.maptime - begun[effect], reason));
		if (effect == Charm) owner.Species = species;
		if (owner.health <= 0) return;
		if (effect == Paralyze) frozen = null;
		if (effect == Charm && reason == "time") owner.target = null;
		if ((effect == Paralyze || effect == Pacify || effect == Charm) && left[Paralyze] <= 0 && left[Pacify] <= 0)
		{
			State st = owner.target && owner.target.health > 0 ? owner.SeeState : owner.SpawnState;
			if (st) owner.SetState(st);
		}
	}

	// The player hit or hurt it: Pacify and Charm end for this monster only, and it turns on the player.
	void HurtByPlayer(Actor player)
	{
		if (left[Pacify] > 0) { owner.target = player; Finish(Pacify, "player hit"); }
		if (left[Charm] > 0) { owner.target = player; Finish(Charm, "player damage"); }
	}

	override void DoEffect()
	{
		super.DoEffect();
		if (!owner || done) return;
		if (owner.health <= 0)
		{
			for (int i = 0; i < Effects; i++) if (left[i] > 0) Finish(i, "death");
			done = true;
			return;
		}
		for (int i = 0; i < Effects; i++)
			if (left[i] > 0 && --left[i] == 0) Finish(i, "time");
		if (left[Paralyze] > 0) HoldStill();
		else if (left[Pacify] > 0) HoldIdle();
		else if (left[Charm] > 0) Turn();
		if (left[Silence] > 0 && left[Paralyze] <= 0 && owner.MissileState && owner.SeeState && owner.InStateSequence(owner.CurState, owner.MissileState))
			owner.SetState(owner.SeeState);
		if (left[0] <= 0 && left[1] <= 0 && left[2] <= 0 && left[3] <= 0 && left[SoulTrap] <= 0) done = true;
	}

	override void Tick()
	{
		super.Tick();
		if (done || !owner) Destroy();
	}

	// Paralyze: no movement, no state change, so no attack. Pain from damage is undone on the next tic.
	void HoldStill()
	{
		owner.vel.xy = (0, 0);
		if (owner.pos.xy != spot) owner.SetOrigin((spot, owner.pos.z), true);
		if (owner.bNoGravity) owner.vel.z = 0;
		if (frozen && owner.CurState != frozen) owner.SetState(frozen, true);
		owner.tics = -1;
	}

	// Pacify: as DoomerfallCalm holds a calmed foe: its idle frames without their actions, no target, no movement.
	void HoldIdle()
	{
		owner.target = null;
		owner.lastHeard = null;
		owner.LastEnemy = null;
		owner.bJustHit = false;
		owner.vel.xy = (0, 0);
		if (shown == null || owner.CurState != shown) Show(owner.SpawnState);
		else if (wait > 0 && --wait == 0) Show(shown.NextState);
		owner.tics = -1;
	}

	void Show(State st)
	{
		for (int i = 0; i < 16 && st && st.Tics == 0; i++) st = st.NextState;
		if (st == null || !Idle(st))
		{
			st = owner.SpawnState;
			for (int i = 0; i < 16 && st && st.Tics == 0; i++) st = st.NextState;
		}
		if (st == null) return;
		if (owner.CurState != st) owner.SetState(st, true);
		shown = owner.CurState;
		wait = st.Tics > 0 ? st.Tics : 0;
	}

	bool Idle(State st)
	{
		return !owner.InStateSequence(st, owner.SeeState) && !owner.InStateSequence(st, owner.MissileState)
			&& !owner.InStateSequence(st, owner.MeleeState) && !owner.InStateSequence(st, owner.FindState("Pain"))
			&& !owner.InStateSequence(st, owner.FindState("Death"));
	}

	// Charm: hunts the nearest other monster; never the player. With nobody to fight it idles.
	void Turn()
	{
		Actor t = owner.target;
		bool bad = !t || t.health <= 0 || t.player || t == owner || IsCharmed(t);
		if (bad || --retarget <= 0)
		{
			retarget = TICRATE;
			Actor best = null;
			double bestDist = 2048;
			let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
			Actor a;
			while (a = Actor(it.Next()))
			{
				if (a == owner || !Eligible(a, caster) || IsCharmed(a)) continue;
				double d = owner.Distance3D(a);
				if (d < bestDist) { bestDist = d; best = a; }
			}
			if (best && best != t)
			{
				owner.target = best;
				DDLog.Debug(String.Format("DFCC charm %s tid %d hunts %s tid %d", owner.GetClassName(), owner.tid, best.GetClassName(), best.tid));
			}
			else if (!best) owner.target = null;
		}
		owner.lastHeard = null;
		owner.LastEnemy = null;
		if (!owner.target) { HoldIdle(); return; }
		shown = null;
		if (owner.SeeState && owner.InStateSequence(owner.CurState, owner.SpawnState)) owner.SetState(owner.SeeState);
	}

	static bool IsCharmed(Actor a)
	{
		let h = DoomerfallCrowdHold(a.FindInventory("DoomerfallCrowdHold"));
		return h && h.left[Charm] > 0;
	}

	// Silence: damage it deals from beyond its melee reach is a ranged attack, so none.
	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags, double angle)
	{
		if (passive || damage <= 0 || left[Silence] <= 0 || !owner || !source) return;
		bool missile = inflictor && inflictor != owner && inflictor.bMissile;
		if (missile || owner.Distance3D(source) > owner.MeleeRange + source.radius + owner.radius + 16)
		{
			newdamage = 0;
			DDLog.Debug(String.Format("DFCC silence stopped %d damage from %s tid %d", damage, owner.GetClassName(), owner.tid));
		}
	}
}

// A range spell's bolt: flies from the player and casts where it hits (a wall, the floor, the sky or a monster), or after
// about 70 m.
class DoomerfallCrowdBolt : Actor
{
	int fx[15];		// DoomerfallCrowdHold.Effects groups of 3
	int age;

	Default
	{
		Projectile;
		Radius 6;
		Height 8;
		Speed 30;
		Damage 0;
		RenderStyle "Add";
		Alpha 0.9;
		Scale 0.6;
		+SKYEXPLODE
		+PAINLESS
		+BLOODLESSIMPACT
		+FORCEXYBILLBOARD
		+NODAMAGETHRUST
	}

	States
	{
	Spawn:
		BAL2 AB 3 Bright;
		Loop;
	Death:
		BAL2 C 4 Bright Land();
		BAL2 DE 4 Bright;
		Stop;
	}

	override void Tick()
	{
		super.Tick();
		if (!bDestroyed && bMissile && ++age > 70) ExplodeMissile();
	}

	void Land()
	{
		DDLog.Debug(String.Format("DFCC bolt landed at %.0f,%.0f,%.0f after %d tics", pos.x, pos.y, pos.z, age));
		Vector3 center = pos + (0, 0, height / 2);
		for (int e = 0; e < DoomerfallCrowdHold.Effects; e++)
			if (fx[e * 3] > 0) DoomerfallCrowdHold.Cast(target, center, e, fx[e * 3], fx[e * 3 + 1], fx[e * 3 + 2]);
	}
}

// The point a crowd spell centers on, for Doom's splash distance and sight check; it lives for one call.
class DoomerfallCrowdSpot : Actor
{
	Default
	{
		Radius 0.5;
		Height 2;	// sight needs a height (P_SightCheckLine stops when the slopes meet)
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
		+DONTSPLASH
		+NOTONAUTOMAP
	}
}

class DoomerfallDetectMark : MapMarker
{
	Default
	{
		Scale 0.4;
	}
}

class DoomerfallCrowd : EventHandler
{
	const SheetValid = 2;
	const SheetFlags = 205;
	const SheetCasts = 210;
	const SheetAtRange = 211;
	const SheetEffects = 212;
	const FDetectEnemy = 0x400;
	const FDetectTreasure = 0x800;
	const FDetectMagic = 0x1000;
	const DetectRange = 40 * DoomerfallRules.UnitsPerMetre;
	const MaxMarks = 200;

	int casts;
	bool known;
	Array<DoomerfallDetectMark> marks;
	int markCounts;

	override void WorldTick()
	{
		if (Actor.DD_SheetValue(SheetValid) != 1 || !playeringame[consoleplayer]) return;
		let mo = players[consoleplayer].mo;
		if (!mo) return;
		int now = Actor.DD_SheetValue(SheetCasts);
		if (!known || now < casts) { casts = now; known = true; }
		else if (now != casts)
		{
			casts = now;
			Cast(mo);
		}
		if (level.maptime % 17 == 0) Detect(mo, Actor.DD_SheetValue(SheetFlags));
	}

	void Cast(PlayerPawn mo)
	{
		if (Actor.DD_SheetValue(SheetAtRange) == 1)
		{
			let bolt = DoomerfallCrowdBolt(mo.SpawnPlayerMissile("DoomerfallCrowdBolt"));
			if (!bolt) return;
			for (int i = 0; i < DoomerfallCrowdHold.Effects * 3; i++) bolt.fx[i] = Actor.DD_SheetValue(SheetEffects + i);
			DDLog.Debug(String.Format("DFCC bolt fired from %.0f,%.0f,%.0f", mo.pos.x, mo.pos.y, mo.pos.z));
			return;
		}
		Vector3 center = Actor.DD_SheetValue(SheetAtRange) == 2 ? DoomerfallTouch.Center(mo) : mo.pos + (0, 0, mo.height / 2);
		for (int e = 0; e < DoomerfallCrowdHold.Effects; e++)
		{
			int enemies = Actor.DD_SheetValue(SheetEffects + e * 3);
			if (enemies > 0) DoomerfallCrowdHold.Cast(mo, center, e, enemies, Actor.DD_SheetValue(SheetEffects + e * 3 + 1), Actor.DD_SheetValue(SheetEffects + e * 3 + 2));
		}
	}

	// The player's hit ends Pacify, and the player's damage ends Charm, on that monster only.
	override void WorldThingDamaged(WorldEvent e)
	{
		if (!e.Thing || e.Damage <= 0 || !e.DamageSource || !e.DamageSource.player) return;
		let h = DoomerfallCrowdHold(e.Thing.FindInventory("DoomerfallCrowdHold"));
		if (h) h.HurtByPlayer(e.DamageSource);
	}

	// Silence: a silenced monster's missiles are removed before they fly (the shooter is set by then).
	override void WorldThingSpawned(WorldEvent e)
	{
		let m = e.Thing;
		if (!m || !m.bMissile || !m.target || m.target.player) return;
		let h = DoomerfallCrowdHold(m.target.FindInventory("DoomerfallCrowdHold"));
		if (!h || h.left[DoomerfallCrowdHold.Silence] <= 0) return;
		DDLog.Debug(String.Format("DFCC silence removed %s from %s tid %d", m.GetClassName(), m.target.GetClassName(), m.target.tid));
		m.Destroy();
	}

	// Detect: one automap mark on each monster (Enemy), pickup or Daggerfall loot (Treasure) and big powerup (Magic)
	// within 40 m, moved every 17 tics.
	void Detect(PlayerPawn mo, int flags)
	{
		int n = 0, enemies = 0, treasure = 0, magic = 0;
		if (flags & (FDetectEnemy | FDetectTreasure | FDetectMagic))
		{
			let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
			Actor a;
			while ((a = Actor(it.Next())) && n < MaxMarks)
			{
				if (a == mo || mo.Distance3D(a) > DetectRange) continue;
				let item = Inventory(a);
				bool isEnemy = (flags & FDetectEnemy) && a.bIsMonster && a.health > 0 && !a.bFriendly;
				bool isMagic = (flags & FDetectMagic) && item && !item.owner && (item.bBigPowerup || item is "PowerupGiver");
				bool isTreasure = (flags & FDetectTreasure) && ((item && !item.owner) || a is "DoomerfallWorldItem" || a is "DoomerfallWorldContainer");
				if (!isEnemy && !isMagic && !isTreasure) continue;
				if (isEnemy) enemies++;
				else if (isMagic) magic++;
				else treasure++;
				if (n >= marks.Size()) marks.Push(DoomerfallDetectMark(Actor.Spawn("DoomerfallDetectMark", a.pos)));
				else if (marks[n]) marks[n].SetOrigin(a.pos, false);
				n++;
			}
		}
		for (int i = marks.Size() - 1; i >= n; i--)
		{
			if (marks[i]) marks[i].Destroy();
			marks.Delete(i);
		}
		int counts = enemies | treasure << 10 | magic << 20;
		if (counts != markCounts)
		{
			markCounts = counts;
			DDLog.Debug(String.Format("DFMAGIC detect marks enemy %d treasure %d magic %d", enemies, treasure, magic));
		}
	}
}
