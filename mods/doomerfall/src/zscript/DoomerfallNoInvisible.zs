// No invisible enemies (owner, 2026-12-06). The encounter pool no longer picks invisible classes, but two paths can
// still put one on a Daggerfall map: a save made before that (the owner's save54: seven RLStealthChaingunguy in
// DDSHD732), and monsters other monsters create (DRLA's Nightmare and Cybernetic Arch-viles raise a dead Spectre as
// the invisible RLNightmareSpectreReborn or RLCyberneticSpectreReborn). Every living monster of a class the pool data
// calls invisible (DoomerfallEncounterData.Invisible) is given DoomerfallStayVisible when a save loads or when it
// spawns. Other maps (standard WADs) are left alone. Static, because a level's own (non-static) handlers get no
// WorldLoaded when a save is restored.
class DoomerfallNoInvisible : StaticEventHandler
{
	override void WorldLoaded(WorldEvent e)
	{
		if (!e.IsSaveGame || !Actor.DD_OnDaggerfallMap()) return;
		let pool = DoomerfallEncounterPool.Get();
		if (!pool) return;
		let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
		Actor mo;
		int n = 0;
		while (mo = Actor(it.Next())) n += Reveal(pool.data, mo);
		if (n) DDLog.Debug(String.Format("NoInvisible: made %d invisible monsters visible on load", n));
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		if (!e.Thing || !e.Thing.bIsMonster || !Actor.DD_OnDaggerfallMap()) return;
		let pool = DoomerfallEncounterPool.Get();
		if (pool && Reveal(pool.data, e.Thing)) DDLog.Debug("NoInvisible: made a spawned " .. e.Thing.GetClassName() .. " visible");
	}

	static int Reveal(DoomerfallEncounterData data, Actor mo)
	{
		if (!mo.bIsMonster || mo.health <= 0 || mo.FindInventory("DoomerfallStayVisible")) return 0;
		if (!data.Invisible((class<Actor>)(mo.GetClass()))) return 0;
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
