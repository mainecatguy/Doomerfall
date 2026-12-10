// No invisible enemies (owner, 2026-12-06). The encounter pool no longer picks invisible classes, but a save made
// before that can still hold them (the owner's save54: seven RLStealthChaingunguy in DDSHD732). On loading a save on a
// Daggerfall map, every living monster of a class the pool calls invisible is made visible and given
// DoomerfallStayVisible, which keeps it drawn normally: some (DRLA's Nightmare Spectre and Mechtre) fade themselves out
// from their own state code, not through Doom's STEALTH flag. Other maps (standard WADs) are left alone. Static,
// because a level's own (non-static) handlers get no WorldLoaded when a save is restored.
class DoomerfallNoInvisible : StaticEventHandler
{
	override void WorldLoaded(WorldEvent e)
	{
		if (!e.IsSaveGame || !Actor.DD_OnDaggerfallMap()) return;
		let pool = DoomerfallEncounterPool.Get();
		double minAlpha = pool ? pool.data.Value("invisible_alpha", 0.35) : 0.35;
		let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
		Actor mo;
		int n = 0;
		while (mo = Actor(it.Next()))
		{
			if (!mo.bIsMonster || mo.health <= 0 || mo.FindInventory("DoomerfallStayVisible")) continue;
			if (!DoomerfallEncounterPool.IsInvisible((class<Actor>)(mo.GetClass()), minAlpha)) continue;
			mo.GiveInventory("DoomerfallStayVisible", 1);
			n++;
		}
		if (n) DDLog.Debug(String.Format("NoInvisible: made %d invisible monsters visible on load", n));
	}
}

// Keeps its owner drawn normally at full alpha, every tic (it runs before the owner's own state code).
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
		if (!Owner) return;
		Owner.bStealth = false;
		if (Owner.Alpha < 1 || Owner.GetRenderStyle() != STYLE_Normal) Owner.A_SetRenderStyle(1, STYLE_Normal);
	}
}
