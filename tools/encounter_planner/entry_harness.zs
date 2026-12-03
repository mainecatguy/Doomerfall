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
			Quest(idx, type, level, max(4, count), k % 9 != 0);
			if (k % 4 == 0) Tiny(idx, type, level, 1 + k % 5, k % 9 != 0, share);
		}
		Console.Printf("ENTRY done");
	}

	// Plan fingerprint: every placement's role, spent points and mook classes, the bosses and the titan.
	static String Print(DoomerfallEncounterPlan p, int only = -1)
	{
		String s = "";
		for (int i = 0; i < p.placements.Size(); i++)
		{
			if (only >= 0 && i != only) continue;
			let pl = p.placements[i];
			s = s .. String.Format("%d:%s:%d:", i, pl.role, pl.spent);
			for (int m = 0; m < pl.mooks.Size(); m++) s = s .. pl.mooks[m].m.cls.GetClassName() .. ",";
			s = s .. ";";
		}
		if (only >= 0) return s;
		for (int k = 0; k < p.bosses.Size(); k++) s = s .. String.Format("b%d", p.bosses[k]);
		return s .. String.Format("t%d", p.titanPlacement);
	}

	// A quest foe in the entry zone (owner, 2026-12-02): placement 3 (the fake's quest placement) planned with its entry
	// flag set must plan exactly as with it clear, so the zone never cuts or reshapes a quest pack.
	//   ENTRY quest idx= role= mooks= spent= same= whole=
	private void Quest(int index, String type, int level, int count, bool walk)
	{
		let a = Fake(index, type, level, count, walk, true);
		let b = Fake(index, type, level, count, walk, true);
		a.placements[3].entry = true;
		b.placements[3].entry = false;
		let pa = DoomerfallEncounterPlanner.Plan(a), pb = DoomerfallEncounterPlanner.Plan(b);
		if (!pa || !pb || !a.placements[3].quest) { Console.Printf("ENTRY error quest-setup idx=%d", index); return; }
		let q = pa.placements[3];
		Console.Printf("ENTRY quest idx=%d role=%s mooks=%d spent=%d same=%d whole=%d", index, q.role, q.mooks.Size(), q.spent,
			Print(pa) == Print(pb), Print(pa, 3) == Print(pb, 3));
	}

	// A tiny dungeon: every placement in the entry zone (no quest). Each keeps the cap and the rest stays unbought.
	//   ENTRY tiny idx= n= before= after= carry= normal= kept= capbad= dropped= basedropped=
	private void Tiny(int index, String type, int level, int count, bool walk, int share)
	{
		let req = Fake(index, type, level, count, walk, false);
		let base = DoomerfallEncounterPlanner.Plan(Fake(index, type, level, count, walk, false));
		for (int i = 0; i < req.placements.Size(); i++) { req.placements[i].entry = true; req.placements[i].quest = false; }
		let p = DoomerfallEncounterPlanner.Plan(req);
		if (!p || !base) { Console.Printf("ENTRY error tiny-plan idx=%d", index); return; }
		int after = 0, normal = 0, kept = 0, capBad = 0;
		for (int i = 0; i < p.placements.Size(); i++)
		{
			let pl = p.placements[i];
			after += pl.spent;
			normal += pl.normal;
			kept += pl.spent;
			if (pl.role != "entry" || pl.spent * 1000 > pl.normal * share) capBad++;
		}
		Console.Printf("ENTRY tiny idx=%d n=%d before=%d after=%d carry=%d normal=%d kept=%d capbad=%d dropped=%d basedropped=%d share=%d",
			index, count, p.entrySpentBefore, after, p.entryCarry, normal, kept, capBad, p.movedDropped, base.movedDropped, share);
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
