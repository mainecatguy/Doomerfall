// Soul Trap (goal magic 5; owner, gamedesign/decisions/20261204-soul-trap-low-priority-owner.md). Soul Trap is a spell
// on enemies (DoomerfallCrowd.zs, DFB_CROWD_SOUL_TRAP): the X nearest monsters within Z metres are trapped for Y seconds.
// A trapped monster that dies, by any hand, sends its soul to Daggerfall (DFB_MAGIC_SOUL), which fills an empty soul gem
// or Azura's Star (DoomerfallSouls.cs). The soul is the Doom monster that died (owner, 2026-12-04): its Doom name and a
// soul value on Daggerfall's enchantment point scale, worked out here from its encounter points.
// While Azura's Star is equipped and empty (DFB_MAGIC_F_AZURAS_STAR), every monster the player kills sends its soul for
// the star (DFB_MAGIC_SOUL_STAR), as Daggerfall's star traps every monster its wearer slays.
// Nothing here runs without a valid Daggerfall sheet, so Doom maps and Doom-only games are unchanged.

class DoomerfallSouls : EventHandler
{
	const SheetValid = 2;
	const SheetFlags = 205;
	const FAzurasStar = 0x2000;
	// Daggerfall's soul values run from 0 (rats) to 8000 enchantment points (a Daedra Lord). A Doom monster's soul is 30
	// points per encounter point: Zombieman 30, Imp 39, Demon 87, Cacodemon 144, Baron of Hell 264, Arch-vile 600,
	// Cyberdemon 1290, capped at the Daedra Lord's 8000.
	const PointsPerEncounterPoint = 30;
	const MaxSoul = 8000;

	// The soul value of a monster: its encounter points (DoomerfallEncounterPool) times 30. A monster the pool does not
	// know counts as many encounter points as a stock monster of its spawn health would (sqrt(health / 20)).
	static int SoulValue(Actor a)
	{
		double points = -1;
		let pool = DoomerfallEncounterPool.Get();
		if (pool)
		{
			class<Actor> cls = a.GetClass();
			for (int i = 0; i < pool.monsters.Size(); i++)
				if (pool.monsters[i].cls == cls) { points = pool.monsters[i].points; break; }
		}
		if (points < 0) points = sqrt(max(1, a.GetSpawnHealth()) / 20.);
		return clamp(int(points * PointsPerEncounterPoint + 0.5), 0, MaxSoul);
	}

	// The name the player sees for the monster, without the separator the network event uses.
	static String SoulName(Actor a)
	{
		String tag = a.GetTag();
		tag.Replace(":", " ");
		if (tag.Length() > 39) tag = tag.Left(39);
		return tag;
	}

	// Who dealt the killing blow. The engine fires WorldThingDamaged with the damage source (the player for bullets,
	// punches, and a missile's direct hit or blast) just before the death, and WorldThingDied carries only the inflictor
	// (a puff, or a missile that has already lost its missile flag), so the source is kept here for the death that follows.
	Actor dying, killer;

	override void WorldThingDamaged(WorldEvent e)
	{
		if (e.Thing && e.Thing.health <= 0 && e.Thing.bIsMonster) { dying = e.Thing; killer = e.DamageSource; }
	}

	override void WorldThingDied(WorldEvent e)
	{
		let m = e.Thing;
		let k = (m && m == dying) ? killer : null;	// no damage event for this death: no known killer
		dying = null; killer = null;
		if (!m || !m.bIsMonster || m.player || Actor.DD_SheetValue(SheetValid) != 1) return;
		let h = DoomerfallCrowdHold(m.FindInventory("DoomerfallCrowdHold"));
		bool trapped = h && h.left[DoomerfallCrowdHold.SoulTrap] > 0;
		bool byPlayer = k && k.player;
		bool star = !trapped && byPlayer && (Actor.DD_SheetValue(SheetFlags) & FAzurasStar);
		if (!trapped && !star) return;
		int value = SoulValue(m);
		String tag = SoulName(m);
		DDLog.Debug(String.Format("DFSOUL %s %s tid %d value %d name '%s'", trapped ? "trapped" : "star", m.GetClassName(), m.tid, value, tag));
		EventHandler.SendNetworkEvent(String.Format("dfm_soul:%d:%d:%s", trapped ? 3 : 4, value, tag));
	}
}
