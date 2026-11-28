// Test harness for passive guard bots (tools/passive_guards/run_passive.py). Inside a converted dungeon (MAP01) it
// waits for the passive guard bots (player pawns other than the console player's), watches them for 10 s (they must
// not attack or chase), sets off one trigger (SCENARIO, chosen by run_passive.py), watches 8 s more, then for "hurt" has
// the player kill the nearest one. Scenarios: hurt (the player hurts one), steal (crouching Use on one until the guards
// turn), door (uses a trespass-warning door twice), quest (Daggerfall's -dfhostiletest), monster (no trigger: an imp
// attacks a guard). Prints PG lines to the console log only.
class PGHarness : EventHandler
{
	const SCENARIO = "@SCENARIO@";
	DFAction warnDoor;
	Actor imp;
	int impStart, botHitsOnImp, stolen;
	int first, attacksBefore, attacksAfter, jumps, startHp, stage, shotsBefore, shotsAfter, hitsBefore, hitsAfter, damageAfter;
	double movedBefore, movedAfter;
	Array<double> lastX, lastY, closest, closestDz;
	Array<Actor> tracked;

	PlayerPawn Bot(int i)
	{
		if (i == consoleplayer || !playeringame[i] || !players[i].mo || players[i].mo.health <= 0) return null;
		return players[i].mo;
	}

	PlayerPawn Nearest(PlayerPawn p)
	{
		PlayerPawn best = null;
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			PlayerPawn b = Bot(i);
			if (b && (!best || p.Distance3D(b) < p.Distance3D(best))) best = b;
		}
		return best;
	}

	// Moves p to a free spot 160-320 units from b that b can see, facing b. Returns p's position.
	Vector3 FindSpotInSight(PlayerPawn p, PlayerPawn b)
	{
		Vector3 old = p.pos;
		for (double r = 320; r >= 160; r -= 80)
		{
			for (double a = 0; a < 360; a += 15)
			{
				Vector2 xy = b.pos.xy + (cos(a), sin(a)) * r;
				Sector s = level.PointInSector(xy);
				double z = s.floorplane.ZatPoint(xy);
				if (abs(z - b.pos.z) > 64 || s.ceilingplane.ZatPoint(xy) - z < p.height) continue;
				p.SetOrigin((xy.x, xy.y, z), false);
				if (p.CheckPosition(xy) && b.CheckSight(p, SF_IGNOREVISIBILITY))
				{
					p.angle = p.AngleTo(b);
					return p.pos;
				}
			}
		}
		p.SetOrigin(old, false);
		return p.pos;
	}

	// Projectiles fired by bots, and bot damage to the console player, before and after the provocation.
	override void WorldThingSpawned(WorldEvent e)
	{
		Actor m = e.Thing;
		if (!first || !m || !m.bMissile || !m.target || !m.target.player || m.target.player == players[consoleplayer]) return;
		if (stage == 0) shotsBefore++; else if (stage == 1) shotsAfter++;
		PlayerPawn p = players[consoleplayer].mo;
		if (p && shotsAfter <= 12)
			Console.Printf("PGSHOT %s from slot %d at %.0f,%.0f,%.0f dist %.0f yawerr %.1f pitch %.1f sees %d", m.GetClassName(), m.target.PlayerNumber(), m.pos.x, m.pos.y, m.pos.z,
				m.Distance3D(p), Actor.DeltaAngle(m.angle, m.AngleTo(p)), m.target.pitch, m.target.CheckSight(p, SF_IGNOREVISIBILITY));
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (imp && e.Thing == imp && e.DamageSource && e.DamageSource.player && e.DamageSource.player != players[consoleplayer]) botHitsOnImp++;
		if (!first || e.Thing != players[consoleplayer].mo || !e.DamageSource || !e.DamageSource.player || e.DamageSource.player == players[consoleplayer]) return;
		if (stage == 0) hitsBefore++;
		else if (stage == 1) { hitsAfter++; damageAfter += e.Damage; }
	}

	override void WorldTick()
	{
		if (!(level.MapName ~== "MAP01" || level.MapName.Left(3) ~== "DDS")) return;
		PlayerPawn p = players[consoleplayer].mo;
		if (!p) return;
		int count = 0;
		for (int i = 0; i < MAXPLAYERS; i++) if (Bot(i)) count++;
		if (!first)
		{
			if (!count) return;
			first = level.maptime;
			startHp = p.health;
			lastX.Resize(MAXPLAYERS); lastY.Resize(MAXPLAYERS);
			for (int i = 0; i < MAXPLAYERS; i++)
			{
				PlayerPawn b = Bot(i);
				if (!b) continue;
				lastX[i] = b.pos.x; lastY[i] = b.pos.y;
				TextureID tex = b.picnum;
				double h = 0;
				if (tex.IsValid()) { Vector2 size = TexMan.GetScaledSize(tex); h = size.y * b.scale.y; }
				Console.Printf("PGBOT slot=%d at %.1f,%.1f,%.1f dist=%.0f tex=%s scale=%.3f spriteheight=%.1f playerheight=%.1f weapon=%s", i, b.pos.x, b.pos.y, b.pos.z,
					p.Distance3D(b), tex.IsValid() ? TexMan.GetName(tex) : "none", b.scale.y, h, p.height, b.player.ReadyWeapon ? b.player.ReadyWeapon.GetClassName() : 'none');
			}
			Console.Printf("PGSTART bots=%d hp=%d", count, p.health);
			return;
		}
		int t = level.maptime - first;
		if (stage == 1)
		{
			// Closest approach of each live bot missile to the player (the first 12 found).
			ThinkerIterator it = ThinkerIterator.Create("Actor");
			Actor m;
			while (m = Actor(it.Next()))
			{
				if (!m.bMissile || !m.target || !m.target.player || m.target.player == players[consoleplayer]) continue;
				int k = tracked.Find(m);
				if (k == tracked.Size())
				{
					if (tracked.Size() >= 12) continue;
					tracked.Push(m); closest.Push(1e9); closestDz.Push(0);
				}
				double d = (m.pos.xy - p.pos.xy).Length();
				if (d < closest[k]) { closest[k] = d; closestDz[k] = m.pos.z - p.pos.z; }
			}
		}
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			PlayerPawn b = Bot(i);
			if (!b) continue;
			double moved = (b.pos.xy - (lastX[i], lastY[i])).Length();
			lastX[i] = b.pos.x; lastY[i] = b.pos.y;
			bool attacking = (b.player.cmd.buttons & BT_ATTACK) != 0;
			if (stage == 0) { movedBefore += moved; attacksBefore += attacking; }
			else { movedAfter += moved; attacksAfter += attacking; jumps += (b.player.cmd.buttons & BT_JUMP) != 0; }
		}
		if (t == 35 * 3 && stage == 0)
		{
			// The arrival hall is walled off from the court: step into the nearest guard's sight, so it could see the
			// player while it ignores them, and the player provokes a guard it can see.
			PlayerPawn n = Nearest(p);
			if (n)
			{
				Vector3 seen = FindSpotInSight(p, n);
				Console.Printf("PGMOVE player to %.1f,%.1f,%.1f in sight of slot %d: %d", seen.x, seen.y, seen.z, n.PlayerNumber(), n.CheckSight(p, SF_IGNOREVISIBILITY));
			}
		}
		if (SCENARIO == "monster" && t == 35 * 4)
		{
			PlayerPawn n = Nearest(p);
			for (double a = 0; n && !imp && a < 360; a += 20)
			{
				Actor m = Actor.Spawn("HellKnight", n.Vec3Offset(cos(a) * 128, sin(a) * 128, 0));
				if (m && m.TestMobjLocation() && m.CheckSight(n, SF_IGNOREVISIBILITY)) { imp = m; m.target = n; impStart = m.health; }
				else if (m) m.Destroy();
			}
			Console.Printf("PGMONSTER spawned %d next to slot %d", imp != null, n ? n.PlayerNumber() : -1);
		}
		if (SCENARIO == "monster" && t > 35 * 4 && t % 70 == 0)
			Console.Printf("PGFIGHT t=%d monster hp=%d/%d bot hits on it=%d bots=%d attacktics=%d hits on player=%d", t / 35, imp ? imp.health : 0, impStart, botHitsOnImp, count, attacksBefore + attacksAfter, hitsBefore + hitsAfter);
		if (SCENARIO == "steal" && t >= 35 * 10 && t < 35 * 17 && stolen < count)
		{
			// One guard each second: stand next to it, face it, then hold crouch and press Use.
			int phase = (t - 350) % 35;
			int seen = 0;
			PlayerPawn n = null;
			for (int i = 0; i < MAXPLAYERS && !n; i++)
				if (Bot(i) && seen++ == stolen) n = Bot(i);
			if (n && phase == 0)
				for (double a = 0; a < 360; a += 30)
				{
					p.SetOrigin(n.Vec3Offset(cos(a) * 48, sin(a) * 48, 0), false);
					p.angle = p.AngleTo(n);
					p.pitch = 0;
					if (p.CheckPosition(p.pos.xy) && p.CheckSight(n, SF_IGNOREVISIBILITY)) break;
				}
			if (n && phase >= 10 && phase < 14)
			{
				p.angle = p.AngleTo(n);
				p.player.cmd.buttons |= BT_CROUCH;
				if (phase == 12) { p.player.cmd.buttons |= BT_USE; p.player.usedown = false; p.CheckUse(); Console.Printf("PGSTEAL slot %d dist %.0f", n.PlayerNumber(), p.Distance2D(n)); }
			}
			if (phase == 34) stolen++;
		}
		if (SCENARIO == "door" && (t == 35 * 10 || t == 35 * 13))
		{
			if (!warnDoor)
			{
				ThinkerIterator it = ThinkerIterator.Create("DFAction");
				DFAction a;
				while (a = DFAction(it.Next()))
					if (a.flag == 99 && a.axis > 5 && a.door && a.index > 0 && a.trigger == DFAction.TR_DOOR) { warnDoor = a; break; }
			}
			if (warnDoor)
			{
				Console.Printf("PGDOOR use: record %d index %d axis %d activations %d open %.0f", warnDoor.loadId, warnDoor.index, warnDoor.axis, warnDoor.activationCount, warnDoor.door.swung);
				warnDoor.door.Toggle(p);
			}
			else Console.Printf("PGDOOR none found");
		}
		if (SCENARIO == "door" && warnDoor && (t == 35 * 12 || t == 35 * 16))
			Console.Printf("PGDOOR after: activations %d swung %.0f moving %d", warnDoor.activationCount, warnDoor.door.swung, warnDoor.door.moving);
		if (t == 35 * 10 && stage == 0)
		{
			Console.Printf("PGIGNORED bots=%d hp=%d->%d moved=%.1f attacktics=%d", count, startHp, p.health, movedBefore, attacksBefore);
			PlayerPawn n = Nearest(p);
			if (n && SCENARIO == "hurt")
			{
				Console.Printf("PGPROVOKE slot %d sees the player: %d", n.PlayerNumber(), n.CheckSight(p, SF_IGNOREVISIBILITY));
				n.DamageMobj(p, p, 5, 'None');
			}
			startHp = p.health;
			stage = 1;
		}
		// The door harness keeps the player in god mode, which refuses every hit. Suspend it while the provoked guards
		// shoot, and restore it after a couple of hits (Daggerfall owns HP, so they would otherwise kill the test player).
		if (stage == 1 && t == 35 * 10 && SCENARIO == "hurt")
		{
			p.GiveInventoryType("PGNoGod");
			p.player.cheats &= ~CF_GODMODE;
		}
		if (stage == 1 && (hitsAfter >= 2 || damageAfter >= 30) && p.FindInventory("PGNoGod"))
		{
			p.TakeInventory("PGNoGod", 1);
			p.player.cheats |= CF_GODMODE;
			Console.Printf("PGGOD restored after %d hits, %d damage, at %.1f s", hitsAfter, damageAfter, (t - 350) / 35.0);
		}
		if (t == 35 * 18 && stage == 1)
		{
			for (int k = 0; k < tracked.Size(); k++)
				Console.Printf("PGMISSILE %d closest %.0f dz %.0f still flying %d", k, closest[k], closestDz[k], tracked[k] != null);
			Console.Printf("PGHOSTILE bots=%d moved=%.1f attacktics=%d jumptics=%d shots=%d hits=%d damage=%d (before provoking: shots=%d hits=%d)", count, movedAfter, attacksAfter, jumps, shotsAfter, hitsAfter, damageAfter, shotsBefore, hitsBefore);
			PlayerPawn n = Nearest(p);
			if (n && SCENARIO == "hurt") n.DamageMobj(p, p, 100000, 'None');
			if (p.FindInventory("PGNoGod")) { p.TakeInventory("PGNoGod", 1); p.player.cheats |= CF_GODMODE; }
			stage = 2;
		}
		if (t == 35 * 21 && stage == 2) Console.Printf("PGKILLED bots=%d", count);
	}
}

// While the player holds this, the door harness does not force god mode (run_passive.py patches it in).
class PGNoGod : Inventory
{
	Default { Inventory.MaxAmount 1; +INVENTORY.UNDROPPABLE; }
}
