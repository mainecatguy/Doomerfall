version "4.14"

// Paired entry zone check (tools/encounter_placer/entry_paired.py). Stands at a town's dungeon door and presses Use (as
// tools/encounter_facts/localwar_harness.zs does), waits inside until the monsters are placed and settled, and reports
// what is near the player at arrival: EZARRIVE with the nearest monster, how many were placed within 500 units of the
// player in a straight line (by their spawn point), how many of those can see the player while still on their spawn
// point, and how many have walked since (awake packs), then one EZNEAR line per monster placed or standing within 500.
// The placer's own count of mooks in the entry zone (by walking distance) is its "DDENC entry zone" line. God mode, NOTARGET; the player never moves or fires.
class EZState : Inventory
{
	Default { Inventory.MaxAmount 1; +INVENTORY.UNDROPPABLE +INVENTORY.UNTOSSABLE }
	int phase, timer, seen, stable;
}

class EZHarness : EventHandler
{
	static const double DOORS[] = { @DOOR@ };	// x, y, z, nx, ny of the town's dungeon door
	const LIMIT = 35 * 120;
	const SETTLE = 35;
	bool done;

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		let st = EZState(p.FindInventory("EZState"));
		if (!st) st = EZState(p.GiveInventoryType("EZState"));
		if (!st) return;
		players[0].cheats |= CF_GODMODE;
		p.bNOTARGET = true;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		st.timer++;
		if (st.phase == 0)
		{
			if (inside || level.maptime < 4 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return;
			p.SetOrigin((DOORS[0] + DOORS[3] * 48, DOORS[1] + DOORS[4] * 48, DOORS[2]), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-DOORS[4], -DOORS[3]);
			if (level.maptime < 8) return;
			CVar.FindCVar("dd_tm_use").SetInt(1);
			st.phase = 1;
			st.timer = 0;
			return;
		}
		if (!inside)
		{
			if (st.timer > LIMIT) { Console.Printf("EZFAIL the dungeon door did not open"); Console.Printf("EZDONE failed"); done = true; }
			return;
		}
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next())) if (a.bIsMonster && a.health > 0) n++;
		if (n > 0 && n == st.seen) st.stable++; else st.stable = 0;
		st.seen = n;
		if (st.stable < SETTLE)
		{
			if (st.timer > LIMIT) { Console.Printf("EZFAIL no monsters placed"); Console.Printf("EZDONE failed"); done = true; }
			return;
		}
		double nearest = 1e9;
		int within = 0, sees = 0, walked = 0;
		it = ThinkerIterator.Create("Actor");
		while (a = Actor(it.Next()))
		{
			if (!a.bIsMonster || a.health <= 0) continue;
			double d = p.Distance3D(a), ds = (a.SpawnPoint - p.pos).Length();
			bool moved = (a.pos.xy - a.SpawnPoint.xy).Length() > 8;
			nearest = min(nearest, ds);
			if (d > 500 && ds > 500) continue;
			bool sight = a.CheckSight(p, SF_IGNOREVISIBILITY);
			if (ds <= 500) { within++; if (!moved) sees += sight; }
			walked += moved;
			Console.Printf("EZNEAR %s spawn %.0f,%.0f,%.0f distance %.0f now %.0f,%.0f distance %.0f walked %d sight %d", a.GetClassName(), a.SpawnPoint.x, a.SpawnPoint.y,
				a.SpawnPoint.z, ds, a.pos.x, a.pos.y, d, moved, sight);
		}
		Console.Printf("EZARRIVE map %s player %.0f,%.0f,%.0f monsters %d nearest %.0f within500 %d seeing %d walked %d", level.MapName, p.pos.x, p.pos.y, p.pos.z, n, nearest,
			within, sees, walked);
		Console.Printf("EZDONE arrived");
		done = true;
	}
}
