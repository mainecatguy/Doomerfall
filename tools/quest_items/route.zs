version "4.14"

// Quest item route (quest_items.py). Static, so it keeps its phase across map changes. Remembers the piles present
// before the test quest starts, takes the new one (the quest item) with Use from a spot on the floor beside it, and in
// a building leaves and goes back in. Mode "load" only reports the piles after a save loads.
class QIRoute : StaticEventHandler
{
	static const double EXITSPOT[] = { @EXIT@ };
	static const double DOOR[] = { @DOOR@ };	// Dungeon mode: the town door into Privateer's Hold
	int phase, timer, attempt;
	bool dungeon, load, building, done;
	Array<String> before;
	String target;
	vector3 itemAt, arrival;
	double arrivalAngle;

	override void OnRegister()
	{
		dungeon = "@MODE@" ~== "dungeon";
		load = "@MODE@" ~== "load";
		building = "@MODE@" ~== "building";
	}

	void Finish(String why) { Console.Printf("QIDONE %s", why); done = true; }

	void Press(PlayerPawn p, vector3 at, double angle, double pitch = 0)
	{
		p.SetOrigin(at, false);
		p.vel = (0, 0, 0);
		p.angle = angle;
		p.pitch = pitch;
		CVar.FindCVar("dd_tm_use").SetInt(1);
	}

	// Lists the piles, and returns the one with the id (or the first that was not there before the quest).
	Actor Piles(String label, String id)
	{
		Actor found = null;
		int n = 0;
		let it = ThinkerIterator.Create("DoomerfallWorldItem");
		DoomerfallWorldItem item;
		while (item = DoomerfallWorldItem(it.Next()))
		{
			n++;
			if (id != "" ? item.dfId == id : before.Find(item.dfId) == before.Size()) found = item;
		}
		if (label != "") Console.Printf("QI %s: %d piles, quest item %s", label, n, found ? "present" : "absent");
		return found;
	}

	// Stands the player where they fit and can see the item, the attempt-th such spot, and presses Use.
	bool TryTake(PlayerPawn p, Actor item)
	{
		while (attempt < 32)
		{
			double a = (attempt % 8) * 45, dist = 32 + 16 * (attempt / 8);
			attempt++;
			vector2 at = item.pos.xy - (cos(a), sin(a)) * dist;
			Sector s = level.PointInSector(at);
			double z = s.NextLowestFloorAt(at.x, at.y, item.pos.z + 8);
			if (abs(item.pos.z - z) > 64) continue;
			vector3 old = p.pos;
			p.SetOrigin((at.x, at.y, z), false);
			if (!p.TestMobjLocation() || !p.CheckSight(item, SF_IGNOREVISIBILITY)) { p.SetOrigin(old, false); continue; }
			double pitch = atan2(z + p.viewheight - item.pos.z, dist);
			Console.Printf("QI use from %.0f %.0f %.0f, item at %.0f %.0f %.0f (height above floor %.0f), attempt %d", at.x, at.y, z, item.pos.x, item.pos.y, item.pos.z, item.pos.z - z, attempt);
			p.SetOrigin((at.x, at.y, z), false);
			p.vel = (0, 0, 0);
			p.angle = a;
			p.pitch = pitch;
			EventHandler.SendNetworkEvent("df_interact");	// Use's item interaction; dd_tm_use only presses doors.
			return true;
		}
		return false;
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";	// MAP01: Privateer's Hold
		timer++;
		switch (phase)
		{
		case 0: // Get inside, then remember the piles there before the quest starts (it arms 8 s in).
			if (dungeon && !inside)
			{
				timer = 0;
				if (level.maptime > 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3 && level.maptime % (35 * 3) == 0)
					Press(p, (DOOR[0] + DOOR[3] * 48, DOOR[1] + DOOR[4] * 48, DOOR[2]), atan2(-DOOR[4], -DOOR[3]));
				break;
			}
			if (load)
			{
				if (timer == 35 * 10) { Piles("after load", "@ID@"); Finish("load"); }
				break;
			}
			if (timer != 35 * 5) break;
			{
				let it = ThinkerIterator.Create("DoomerfallWorldItem");
				DoomerfallWorldItem item;
				while (item = DoomerfallWorldItem(it.Next())) before.Push(item.dfId);
				Console.Printf("QI before the quest: %d piles in %s", before.Size(), level.MapName);
			}
			phase = 1;
			timer = 0;
			break;
		case 1: // Wait for the quest item to show.
		{
			let item = DoomerfallWorldItem(Piles("", ""));
			if (!item)
			{
				if (timer > 35 * 30) { Piles("timed out", ""); Finish("failed"); }
				break;
			}
			target = item.dfId;
			itemAt = item.pos;
			Console.Printf("QI quest item shows: id %s, picnum %s", target, TexMan.GetName(item.picnum));
			phase = 2;
			timer = 0;
			break;
		}
		case 2: // Use it, trying another spot every 3 s until it is gone.
		{
			let item = Piles("", target);
			if (!item)
			{
				Console.Printf("QITAKEN after %d attempts", attempt);
				phase = building ? 3 : 6;
				timer = 0;
				break;
			}
			if (timer % (35 * 3) != 35) break;
			if (!TryTake(p, item)) { Console.Printf("QIFAIL no spot left to take it from"); Finish("failed"); }
			break;
		}
		case 3: // Let the turn-in happen, then leave through the exit door (the map change autosaves).
			if (timer < 35 * 14) break;
			if (!inside) { arrival = p.pos; arrivalAngle = p.angle; Console.Printf("QIOUTSIDE %s", level.MapName); phase = 4; timer = 0; break; }
			if (timer > 35 * 40) { Console.Printf("QIFAIL could not leave"); Finish("failed"); break; }
			if (timer % (35 * 3) == 2) Press(p, (EXITSPOT[0] + EXITSPOT[3] * 40, EXITSPOT[1] + EXITSPOT[4] * 40, EXITSPOT[2]), atan2(-EXITSPOT[4], -EXITSPOT[3]));
			break;
		case 4: // Go back in through the door just left.
			if (inside) { phase = 5; timer = 0; break; }
			if (timer > 35 * 34) { Console.Printf("QIFAIL could not go back in"); Finish("failed"); break; }
			if (timer >= 35 * 4 && timer % (35 * 3) == 0) Press(p, arrival, arrivalAngle + 180);
			break;
		case 5:
			if (timer == 35 * 8) { Piles("after re-entry", target); Finish("route"); }
			break;
		case 6: // Dungeon: let the turn-in happen, then Use an ordinary pile, which should still open Daggerfall's window.
			if (timer == 35 * 16) { Piles("16 s after taking", target); phase = 7; timer = 0; }
			break;
		case 7:
		{
			// The pile nearest the player among those there before the quest.
			Actor nearest = null;
			let it = ThinkerIterator.Create("DoomerfallWorldItem");
			DoomerfallWorldItem other;
			while (other = DoomerfallWorldItem(it.Next()))
				if (before.Find(other.dfId) != before.Size() && (!nearest || p.Distance3D(other) < p.Distance3D(nearest))) nearest = other;
			if (!nearest) { Console.Printf("QIFAIL no ordinary pile"); Finish("failed"); break; }
			if (timer % (35 * 4) == 35 && timer < 35 * 12) { Console.Printf("QI ordinary pile %s", DoomerfallWorldItem(nearest).dfId); attempt = 8; TryTake(p, nearest); }
			if (timer == 35 * 14) Finish("route");
			break;
		}
		}
	}
}
