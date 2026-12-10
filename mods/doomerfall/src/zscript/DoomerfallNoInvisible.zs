// No invisible enemies (owner, 2026-12-06). The encounter pool no longer picks invisible classes, but a save made
// before that can still hold them (the owner's save54: seven RLStealthChaingunguy in DDSHD732). On loading a save on a
// Daggerfall map, every living monster of a class the pool calls invisible is made visible: Doom's STEALTH flag is
// cleared and it is drawn normally at full alpha. Other maps (standard WADs) are left alone.
class DoomerfallNoInvisible : EventHandler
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
			if (!mo.bIsMonster || mo.health <= 0 || !DoomerfallEncounterPool.IsInvisible((class<Actor>)(mo.GetClass()), minAlpha)) continue;
			mo.bStealth = false;
			mo.A_SetRenderStyle(1, STYLE_Normal);
			n++;
		}
		if (n) DDLog.Debug(String.Format("NoInvisible: made %d invisible monsters visible on load", n));
	}
}
