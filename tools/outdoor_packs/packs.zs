version "4.14"

// Outdoor pack test (outdoor_packs.py). Daggerfall's -dfoutdoorpacktest makes the next outdoor encounter certain and
// moves its clock to a spawn window. This counts living hostile monsters near the player: when the pack arrives it
// reports it, autosaves mid-fight (fight runs), then kills the pack and reports Doom's rest rule (dd_bridge.cpp
// RestState: no live hostile within 360 units or hunting the player in sight). A load run counts what the save brought
// back, then kills and checks the same way. @WILD@: first leave the town for the wilderness. @LOAD@: a load run.
class QPHarness : EventHandler
{
	int timer, phase, baseline, peak;

	static bool Hostile(Actor mo) { return mo && mo.bISMONSTER && mo.health > 0 && !mo.bFRIENDLY && !mo.bCORPSE; }

	int Living(Actor p, double range)
	{
		int n = 0;
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (Hostile(mo) && p.Distance3D(mo) < range) n++;
		return n;
	}

	bool RestBlocked(Actor p)
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (Hostile(mo) && (p.Distance3D(mo) <= 360 || (mo.target == p && mo.CheckSight(p, SF_IGNOREVISIBILITY)))) return true;
		return false;
	}

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo || phase >= 9) return;
		let p = players[0].mo;
		players[0].cheats |= CF_GODMODE;
		timer++;
		if (@WILD@ && level.MapName.Left(3) ~== "DDT")
		{
			if (level.maptime % (35 * 5) == 0 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3)
			{
				Console.Printf("QP leaving town from %.0f %.0f %.0f", p.pos.x, p.pos.y, p.pos.z);
				p.SetOrigin((p.pos.x, p.pos.y - 6000, p.pos.z + 64), false);
				p.vel = (0, 0, 0);
			}
			return;
		}
		int near = Living(p, 2048);
		if (level.maptime % 350 == 1) Console.Printf("QP map %s hostile within 2048: %d (phase %d)", level.MapName, near, phase);
		switch (phase)
		{
		case 0:	// settle, then take the baseline (a load run: the save's pack is the count)
			if (timer < 35 * 4) break;
			baseline = @LOAD@ ? 0 : near;
			Console.Printf("QP baseline %d", baseline);
			phase = 1; timer = 0;
			break;
		case 1:	// wait for the pack
			if (near > baseline) { peak = near; phase = 2; timer = 0; }
			else if (timer > 35 * 150) { Console.Printf("QP no pack arrived"); Console.Printf("QPDONE nopack"); phase = 9; }
			break;
		case 2:	// let the whole pack spawn and close in
			peak = max(peak, near);
			if (timer < 35 * 4) break;
			Console.Printf("QP pack %d hostile near the player (baseline %d)%s", peak - baseline, baseline, @LOAD@ ? " after the load" : "");
			if (!@LOAD@) { Console.Printf("QPSAVE autosave mid-fight"); LevelLocals.MakeAutoSave(); }
			phase = 3; timer = 0;
			break;
		case 3:	// kill every hostile near the player
			if (timer < 35 * 3) break;
			{
				Actor mo;
				int killed = 0;
				let it = ThinkerIterator.Create("Actor");
				while (mo = Actor(it.Next()))
					if (Hostile(mo) && p.Distance3D(mo) < 4096) { mo.DamageMobj(p, p, mo.health + 1000, 'None', DMG_FORCED); killed++; }
				Console.Printf("QP killed %d", killed);
			}
			phase = 4; timer = 0;
			break;
		case 4:
			if (timer < 35 * 3) break;
			Console.Printf("QP rest %s, hostile within 2048: %d", RestBlocked(p) ? "blocked" : "allowed", Living(p, 2048));
			Console.Printf("QPDONE");
			phase = 9;
			break;
		}
	}
}
