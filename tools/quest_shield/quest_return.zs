version "4.14"

// Quest targets keep their protection when the player comes back (goal questshield 01), paired: after a real New Game
// arrival in Privateer's Hold, Daggerfall starts the kill quest M0C00Y11 there (-dfquestfoetest) and Doom spawns its
// foe. This harness:
//   1. finds the foe (the one monster with spell rank 2: a quest foe's leader), checks it carries the shield, and hurts
//      it once as the player (so the world table keeps it, hurt, when the player leaves);
//   2. walks out of the dungeon's exit, waits outside, and comes back in through the dungeon's door, as a player would;
//   3. finds the foe again, checks it is the same hurt foe, and counts for 5 s the tics it carries the shield;
//   4. hits it five times directly as other monsters (DamageMobj, as a shot does) and counts the damage dealt.
// Test only. Every line starts with PDQR; PDDONE ends the run (tools/quest_shield/quest_shield.py reads them).
class QRHarness : StaticEventHandler
{
	static const double DOORSPOT[] = { @DOOR@ };	// the dungeon door on its entrance map DDT07154: x, y, z, nx, ny
	static const double EXITSPOT[] = { @EXIT@ };	// the dungeon's exit (DDDUNGN): x, y, z, nx, ny
	const WAIT_LIMIT = 35 * 150;
	const STEP_LIMIT = 35 * 40;
	const WATCH = 35 * 5;

	int phase, timer, waited, hurtHealth, shieldedTics, watchedTics, directDealt, directTries;
	String leaderName;
	Actor leader;
	bool done;

	void Finish(String how) { Console.Printf("PDDONE %s", how); done = true; }

	static bool Shielded(Actor a)
	{
		for (let i = a.Inv; i; i = i.Inv) if (i.GetClassName() == 'DoomerfallQuestShield') return true;
		return false;
	}

	static Actor FindLeader()
	{
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next()))
			if (a.bIsMonster && !a.player && a.health > 0 && a.DD_SpellRank() == 2) return a;
		return null;
	}

	static bool Inside() { return level.MapName ~== "MAP01"; }
	static bool Ready() { return CVar.FindCVar("dd_sync_df_phase").GetInt() == 3; }

	void Use(PlayerPawn p, double x, double y, double z, double nx, double ny, double off)
	{
		p.SetOrigin((x + nx * off, y + ny * off, z), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-ny, -nx);
	}

	override void WorldTick()
	{
		if (done || !playeringame[consoleplayer]) return;
		let p = players[consoleplayer].mo;
		if (!p) return;
		players[consoleplayer].cheats |= CF_GODMODE | CF_NOTARGET;
		timer++;
		switch (phase)
		{
		case 0:	// In the dungeon: find the foe, check its shield, hurt it.
			if (!Inside() || !Ready()) return;
			if (++waited > WAIT_LIMIT) { Finish("noleader"); return; }
			leader = FindLeader();
			if (!leader) return;
			leaderName = leader.GetClassName();
			int before = leader.health;
			leader.DamageMobj(p, p, 5, 'None');
			hurtHealth = leader.health;
			leader.target = null;	// it stays where it is; only the hurt is wanted
			Console.Printf("PDQRFIRST %s health %d -> %d of %d shield %d", leaderName, before, hurtHealth, leader.SpawnHealth(), Shielded(leader));
			Console.Printf("PDQRFROZEN %d", !!(players[consoleplayer].cheats & CF_TOTALLYFROZEN));	// the new game's freeze must be over
			phase = 1;
			timer = 0;
			break;
		case 1:	// Walk out through the exit.
			if (!Inside()) { Console.Printf("PDQROUT %s", level.MapName); leader = null; phase = 2; timer = 0; break; }
			if (timer == 35) Use(p, EXITSPOT[0], EXITSPOT[1], EXITSPOT[2], EXITSPOT[3], EXITSPOT[4], 40);
			if (timer == 40) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer > STEP_LIMIT) { Finish("exitstuck"); return; }
			break;
		case 2:	// Outside: wait, then use the dungeon's door.
			if (Inside()) { Console.Printf("PDQRBACK"); phase = 3; timer = 0; waited = 0; break; }
			if (!Ready() || level.maptime < 35 * 3) { timer = 0; break; }
			if (timer == 1) Use(p, DOORSPOT[0], DOORSPOT[1], DOORSPOT[2], DOORSPOT[3], DOORSPOT[4], 48);
			if (timer % 70 == 6) { Use(p, DOORSPOT[0], DOORSPOT[1], DOORSPOT[2], DOORSPOT[3], DOORSPOT[4], 48); CVar.FindCVar("dd_tm_use").SetInt(1); }
			if (timer > STEP_LIMIT) { Finish("doorstuck"); return; }
			break;
		case 3:	// Back in: find the foe again, then watch its shield.
			if (!Ready()) return;
			if (!leader)
			{
				if (++waited > STEP_LIMIT) { Finish("leadergone"); return; }
				leader = FindLeader();
				if (!leader) return;
				Console.Printf("PDQRAGAIN %s health %d (hurt to %d before leaving) shield %d", leader.GetClassName(), leader.health, hurtHealth, Shielded(leader));
				timer = 0;
				return;
			}
			if (leader.health <= 0) { Finish("leaderdied"); return; }
			watchedTics++;
			if (Shielded(leader)) shieldedTics++;
			if (timer >= WATCH) { Direct(); Finish("ok"); }
			break;
		}
	}

	// Five hits from other monsters straight onto the foe, as their shots would.
	void Direct()
	{
		let it = ThinkerIterator.Create("Actor");
		Actor m;
		while ((m = Actor(it.Next())) && directTries < 5)
		{
			if (m == leader || !m.bIsMonster || m.player || m.health <= 0 || m.bFriendly) continue;
			directTries++;
			int before = leader.health;
			leader.DamageMobj(m, m, 10, 'None');
			directDealt += before - leader.health;
		}
		Console.Printf("PDQRREPORT shielded-tics %d of %d direct-tries %d dealt-by-monsters %d health %d", shieldedTics, watchedTics, directTries, directDealt, leader.health);
	}
}
