version "4.14"

// Quest targets stay out of monster fights (owner, 2026-12-10), paired: after a real New Game arrival in Privateer's
// Hold (a Civil War) Daggerfall starts the kill quest M0C00Y11 there (-dfquestfoetest), and Doom spawns its foe. This
// harness finds that foe (the one monster with spell rank 2, a quest foe's leader; a Civil War dungeon has no titans)
// and then, counted from when it is found:
//   0 s    the player is out of the fight (god mode, no target);
//   1 s    the foe is put beside a Civil War army, in the crossfire;
//   1-16 s every hit between it and another monster, and every monster targeting it or targeted by it, is counted;
//   16 s   five direct hits each way between it and war monsters (DamageMobj, as a shot does): the dealt damage and
//          the targets after;
//   17 s   the player is back in (god mode only), the foe is put in front of the player and the player hits it once;
//   17-32 s whether it targets the player and attacks;
//   32 s   the player kills it; Daggerfall should count the kill (tools/quest_shield/quest_shield.py reads its log).
// Test only. Every line starts with PDQS; PDDONE ends the run.
// On the player: counts the leader's hits on it. Passive modifiers run before god mode cancels the hit.
class QSHitCounter : Inventory
{
	Actor from;
	int hits;
	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags, double angle)
	{
		if (passive && damage > 0 && from && source == from) hits++;
	}
}

class QSHarness : EventHandler
{
	const PLACE_AT = 35;
	const DIRECT_AT = 35 * 16;
	const PLAYER_AT = 35 * 17;
	const KILL_AT = 35 * 32;
	const END_AT = 35 * 36;
	const WAIT_LIMIT = 35 * 150;

	Actor leader;
	String leaderName;
	int found, waited;
	bool done, killed, leaderDied;
	int hitsByMonsters, damageByMonsters, hitsOnMonsters, damageOnMonsters, damageByPlayer, damageToPlayer;
	int targetedTics, targeters, leaderTargetedMonsterTics, rank2;
	int directIn, directOut, directTargetSwitch, directTries;
	int playerTargetTics, attackTics, warAlive, warDeaths;
	Array<Actor> seenTargeters;

	void Finish(String how) { Console.Printf("PDDONE %s", how); done = true; }

	static bool InWar(Actor a) { return a && a.bIsMonster && !a.player && a.health > 0 && (a.tid == 31741 || a.tid == 31742); }

	PlayerPawn Me() { return players[consoleplayer].mo; }

	// By name, so the harness also loads with a build that has no shield (the control run).
	static bool Shielded(Actor a)
	{
		for (let i = a.Inv; i; i = i.Inv) if (i.GetClassName() == 'DoomerfallQuestShield') return true;
		return false;
	}

	static String Cls(Actor a) { String s = "none"; if (a) s = a.GetClassName(); return s; }

	override void WorldThingDamaged(WorldEvent e)
	{
		if (done || !leader || !e.Thing) return;
		Actor src = e.DamageSource;
		if (e.Thing == leader)
		{
			if (src && src.player) damageByPlayer += e.Damage;
			else if (src && src != leader && src.bIsMonster) { hitsByMonsters++; damageByMonsters += e.Damage; Console.Printf("PDQSHIT by %s tid %d for %d", src.GetClassName(), src.tid, e.Damage); }
		}
		else if (src == leader)
		{
			if (e.Thing.player) damageToPlayer += e.Damage;
			else if (e.Thing.bIsMonster) { hitsOnMonsters++; damageOnMonsters += e.Damage; Console.Printf("PDQSHITOUT on %s tid %d for %d", e.Thing.GetClassName(), e.Thing.tid, e.Damage); }
		}
	}

	override void WorldThingDied(WorldEvent e)
	{
		if (done || !e.Thing) return;
		if (e.Thing == leader)
		{
			leaderDied = true;
			Actor src = e.DamageSource;
			Console.Printf("PDQSDIED leader at %d by %s (player kill phase %d)", found ? level.maptime - found : -1, Cls(src), killed);
		}
		else if (e.Thing.tid == 31741 || e.Thing.tid == 31742) warDeaths++;
	}

	Actor FindLeader()
	{
		let it = ThinkerIterator.Create("Actor");
		Actor a, best;
		int n = 0;
		while (a = Actor(it.Next()))
			if (a.bIsMonster && !a.player && a.health > 0 && a.DD_SpellRank() == 2) { n++; if (!best) best = a; }
		rank2 = n;
		return best;
	}

	// A free spot about `dist` from `at`, tried round a circle with the leader's own body.
	bool MoveNear(Actor at, double dist)
	{
		vector3 old = leader.pos;
		for (int i = 0; i < 16; i++)
		{
			double ang = i * 22.5;
			vector3 spot = at.Vec3Offset(cos(ang) * dist, sin(ang) * dist, 0);
			leader.SetOrigin(spot, false);
			leader.SetZ(leader.floorz);
			if (leader.TestMobjLocation() && leader.CheckSight(at)) return true;
		}
		leader.SetOrigin(old, false);
		return false;
	}

	void Direct(DoomerfallCivilWar w)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor m;
		while ((m = Actor(it.Next())) && directTries < 5)
		{
			if (!InWar(m) || m == leader) continue;
			directTries++;
			Actor before = leader.target, monBefore = m.target;
			directIn += leader.DamageMobj(m, m, 20, 'None');
			directOut += m.DamageMobj(leader, leader, 20, 'None');
			if (leader.target == m && before != m) directTargetSwitch++;
			if (m.target == leader && monBefore != leader) directTargetSwitch++;
		}
		Console.Printf("PDQSDIRECT tries %d dealt-to-leader %d dealt-by-leader %d target-switches %d leader-health %d", directTries, directIn, directOut, directTargetSwitch, leader.health);
	}

	override void WorldTick()
	{
		if (done) return;
		let me = Me();
		if (!me) return;
		if (!leader && !found)
		{
			if (++waited > WAIT_LIMIT) { Finish("noleader"); return; }
			leader = FindLeader();
			if (!leader) return;
			found = level.maptime;
			leaderName = leader.GetClassName();
			players[consoleplayer].cheats |= CF_GODMODE | CF_NOTARGET;
			let w = DoomerfallCivilWar.Find();
			Console.Printf("PDQSLEADER %s health %d shield %d tid %d hate %d rank2 %d war %d riggedA %d riggedB %d", leaderName, leader.health,
				Shielded(leader), leader.tid, leader.TIDtoHate, rank2, w != null, w ? w.riggedA : 0, w ? w.riggedB : 0);
			String inv = "";
			for (let i = leader.Inv; i; i = i.Inv) inv = inv .. " " .. i.GetClassName();
			Console.Printf("PDQSINV%s", inv);
			return;
		}
		int t = level.maptime - found;
		if (!leader || leader.health <= 0)
		{
			if (!killed) { Console.Printf("PDQSLOST leader gone at %d", t); Report(); Finish("leaderlost"); }
			else if (t >= END_AT) { Report(); Finish("ok"); }
			return;
		}
		// Who targets whom, every tic.
		if (t >= PLACE_AT && t < PLAYER_AT)
		{
			let it = ThinkerIterator.Create("Actor");
			Actor m;
			bool any = false;
			while (m = Actor(it.Next()))
			{
				if (m == leader || !m.bIsMonster || m.health <= 0 || m.target != leader) continue;
				any = true;
				if (seenTargeters.Find(m) == seenTargeters.Size()) { seenTargeters.Push(m); targeters++; Console.Printf("PDQSTARGETED by %s tid %d at %d", m.GetClassName(), m.tid, t); }
			}
			if (any) targetedTics++;
			if (leader.target && leader.target != me && leader.target.bIsMonster) leaderTargetedMonsterTics++;
		}
		if (t == PLACE_AT)
		{
			// The nearest living war monster to the player: its army is where the fight is.
			let it = ThinkerIterator.Create("Actor");
			Actor m, best;
			double bd = 1e9;
			warAlive = 0;
			while (m = Actor(it.Next()))
			{
				if (!InWar(m) || m == leader) continue;
				warAlive++;
				double d = m.Distance2D(me);
				if (d < bd) { bd = d; best = m; }
			}
			bool moved = best && (MoveNear(best, 96) || MoveNear(best, 160));
			Console.Printf("PDQSPLACE war monsters alive %d, beside %s tid %d: %d", warAlive, Cls(best), best ? best.tid : 0, moved);
		}
		if (t == DIRECT_AT) Direct(DoomerfallCivilWar.Find());
		if (t == PLAYER_AT)
		{
			players[consoleplayer].cheats &= ~CF_NOTARGET;
			let c = QSHitCounter(me.GiveInventoryType("QSHitCounter"));
			if (c) c.from = leader;
			leader.target = null;
			leader.lastenemy = null;
			bool moved = MoveNear(me, 192) || MoveNear(me, 128);
			leader.DamageMobj(me, me, 1, 'None');
			Console.Printf("PDQSPLAYER put in front of the player %d, target after a hit %s", moved, Cls(leader.target));
		}
		if (t > PLAYER_AT && t < KILL_AT)
		{
			if (leader.target == me) playerTargetTics++;
			// Attacking: a state declared under a Missile or Melee label (DRLA's MissileProper, for one). A spawn event
			// cannot tell its shots: a puff is named by its shooter only after the event.
			String label = Actor.DD_StateLabel(leader.CurState);
			if (leader.target == me && (label.IndexOf("Missile") >= 0 || label.IndexOf("Melee") >= 0)) attackTics++;
			if ((t - PLAYER_AT) % 70 == 1)
				Console.Printf("PDQSSTATE %d state %s tics %d dist %.0f sight %d reaction %d movecount %d dormant %d frozen %d", t, Actor.DD_StateLabel(leader.CurState),
					leader.tics, leader.Distance3D(me), leader.CheckSight(me), leader.reactiontime, leader.movecount, leader.bDormant, leader.isFrozen());
		}
		if (t == KILL_AT)
		{
			Report();
			killed = true;
			leader.DamageMobj(me, me, leader.health + 1000, 'None', DMG_FORCED);
		}
	}

	void Report()
	{
		Console.Printf("PDQSREPORT leader %s hits-by-monsters %d damage-by-monsters %d hits-on-monsters %d damage-on-monsters %d targeted-tics %d targeters %d leader-targeted-monster-tics %d",
			leaderName, hitsByMonsters, damageByMonsters, hitsOnMonsters, damageOnMonsters, targetedTics, targeters, leaderTargetedMonsterTics);
		let c = QSHitCounter(Me().FindInventory("QSHitCounter"));
		Console.Printf("PDQSREPORT player-target-tics %d attack-tics %d hits-on-player %d damage-by-player %d war-deaths %d", playerTargetTics, attackTics, c ? c.hits : 0, damageByPlayer, warDeaths);
	}
}
