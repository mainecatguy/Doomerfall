version "4.14"

// Entry zone planner test (tools/encounter_planner/run_entry_test.py). Plans many fake dungeons twice, once with no
// entry zone and once with some placements flagged as in it (EncounterBudget.zs EntryRoom), and prints per dungeon:
//   ENTRY dungeon idx= type= level= n= zone= before= after= carry= cheapest= dropped= base= zonebad= emptybad= movedin=
// before/after: every placement's centipoints before and after EntryRoom; base: the same dungeon planned with no zone.
// zonebad: zone placements over entry_points_share of their normal points; emptybad: a zone placement with no monster
// but points, or with points but no monster; movedin: points Move put into a zone placement (must be 0).
// Ends with ENTRY done.
class DoomerfallEntryHarness : StaticEventHandler
{
	bool done;

	override void WorldLoaded(WorldEvent e)
	{
		if (done) return;
		done = true;
		let pool = DoomerfallEncounterPool.Get();
		if (!pool) { Console.Printf("ENTRY error no-pool"); Console.Printf("ENTRY done"); return; }
		static const String types[] = { "Crypt", "Mine", "Prison", "Coven", "HumanStronghold", "DragonsDen", "RuinedCastle",
			"SpiderNest", "Laboratory", "VampireHaunt", "OrcStronghold", "GiantStronghold", "HarpyNest", "NaturalCave" };
		int share = int(pool.data.Value("entry_points_share", 0.30) * 1000 + 0.5);
		for (int k = 0; k < 400; k++)
		{
			int idx = 3000 + k * 7;
			String type = types[k % types.Size()];
			int level = (k * 11) % 31;
			int count = 3 + (k * 37) % 120;
			Run(idx, type, level, count, k % 9 != 0, share);
		}
		Console.Printf("ENTRY done");
	}

	static DoomerfallEncounterRequest Fake(int index, String type, int level, int count, bool walk, bool zone)
	{
		let req = DoomerfallEncounterBudgetTest.Fake(index, type, level, count, walk);
		// The zone: the first placements along the path (as near the way in) and, for variety, about one in six others,
		// so bosses' and titans' candidates and every role meet it.
		for (int i = 0; zone && i < req.placements.Size(); i++)
		{
			let p = req.placements[i];
			int h = DoomerfallEncounterRng.Combine(index * 31, i);
			p.entry = i < 2 || (h & 0x7FFFFFFF) % 6 == 0;
		}
		return req;
	}

	private void Run(int index, String type, int level, int count, bool walk, int share)
	{
		let base = DoomerfallEncounterPlanner.Plan(Fake(index, type, level, count, walk, false));
		let req = Fake(index, type, level, count, walk, true);
		let p = DoomerfallEncounterPlanner.Plan(req);
		if (!p || !base) { Console.Printf("ENTRY error no-plan idx=%d", index); return; }
		int cheapest = 0;
		for (int i = 0; i < DoomerfallEncounterPool.Get().monsters.Size(); i++)
		{
			let m = DoomerfallEncounterPool.Get().monsters[i];
			if (m.capped || DoomerfallEncounterPlanner.Cost(m) <= 0) continue;
			if (!cheapest || DoomerfallEncounterPlanner.Cost(m) < cheapest) cheapest = DoomerfallEncounterPlanner.Cost(m);
		}
		int zone = 0, zoneBad = 0, emptyBad = 0, after = 0, empty = 0, bossIn = 0;
		for (int i = 0; i < p.placements.Size(); i++)
		{
			let pl = p.placements[i];
			after += pl.spent;
			int sum = 0;
			for (int m = 0; m < pl.mooks.Size(); m++) sum += pl.mooks[m].cost;
			if (sum != pl.spent) emptyBad++;
			if (!req.placements[i].entry || req.placements[i].quest) continue;
			zone++;
			if (pl.role != "entry") zoneBad++;
			if (pl.spent * 1000 > pl.normal * share) zoneBad++;
			if (!pl.mooks.Size()) empty++;
			if (p.bosses.Find(i) != p.bosses.Size() || p.titanPlacement == i) bossIn++;
		}
		// Hooks after planning: a Move from any placement must never land in the zone.
		int movedIn = 0, dropped = p.movedDropped;
		Array<bool> none;
		for (int i = 0; i < min(3, p.placements.Size()); i++)
		{
			int to = DoomerfallEncounterPlanner.Move(p, i, 1000, none);
			if (to >= 0 && req.placements[to].entry && !req.placements[to].quest) movedIn++;
		}
		Console.Printf("ENTRY dungeon idx=%d type=%s level=%d n=%d zone=%d empty=%d before=%d after=%d carry=%d cheapest=%d dropped=%d base=%d basedropped=%d zonebad=%d emptybad=%d bossin=%d movedin=%d",
			index, p.theme, level, count, zone, empty, p.entrySpentBefore, after, p.entryCarry, cheapest, dropped, base.spentPoints, base.movedDropped,
			zoneBad, emptyBad, bossIn, movedIn);
	}
}
