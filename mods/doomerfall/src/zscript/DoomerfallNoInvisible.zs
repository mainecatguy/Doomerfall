// No invisible enemies (owner, 2026-12-06). The encounter pool never picks a class the data file blocks as invisible,
// but some can still appear on a Daggerfall map: a save made before the fix (the owner's save54: seven
// RLStealthChaingunguy in DDSHD732), and monsters other monsters create (DRLA's Nightmare and Cybernetic Arch-viles
// raise a dead Spectre as the invisible RLNightmareSpectreReborn or RLCyberneticSpectreReborn; summoners). Such a
// monster is given DoomerfallStayVisible. Whether a class is invisible was decided once, when the pool was built
// (DoomerfallEncounterPool.invisibleClasses); here it is one name lookup per monster. Standard WAD maps are left alone.
// Static, because a level's own (non-static) handlers get no WorldLoaded when a save is restored.
class DoomerfallNoInvisible : StaticEventHandler
{
	DoomerfallEncounterPool pool;   // set on a Daggerfall map, null elsewhere

	// Each map start and save load: things placed by the map or restored from the save exist before this runs.
	override void WorldLoaded(WorldEvent e)
	{
		pool = Actor.DD_OnDaggerfallMap() ? DoomerfallEncounterPool.Get() : null;
		if (!pool) return;
		let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
		Actor mo;
		int n = 0;
		while (mo = Actor(it.Next())) if (mo.bIsMonster) n += Reveal(pool, mo);
		if (n) DDLog.Debug(String.Format("NoInvisible: made %d invisible monsters visible as the map loaded", n));
	}

	override void WorldUnloaded(WorldEvent e) { pool = null; }

	// Monsters made during play. The cost per spawn is a pointer test, a flag test and, for a monster, one lookup.
	override void WorldThingSpawned(WorldEvent e)
	{
		if (pool && e.Thing && e.Thing.bIsMonster && Reveal(pool, e.Thing))
			DDLog.Debug("NoInvisible: made a spawned " .. e.Thing.GetClassName() .. " visible");
	}

	static int Reveal(DoomerfallEncounterPool pool, Actor mo)
	{
		if (!pool.IsBlockedInvisible(mo.GetClassName()) || mo.health <= 0 || mo.FindInventory("DoomerfallStayVisible")) return 0;
		mo.GiveInventory("DoomerfallStayVisible", 1);
		return 1;
	}
}

// Keeps its living owner drawn normally at full alpha. It runs each tic before the owner's own state code, so a class
// that fades itself (DRLA's Nightmare Spectre and Mechtre) is drawn at most one tic dimmed before it is reset.
class DoomerfallStayVisible : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	override void DoEffect()
	{
		Super.DoEffect();
		if (!Owner || Owner.health <= 0) return;
		Owner.bStealth = false;
		if (Owner.Alpha < 1 || Owner.GetRenderStyle() != STYLE_Normal) Owner.A_SetRenderStyle(1, STYLE_Normal);
	}
}
