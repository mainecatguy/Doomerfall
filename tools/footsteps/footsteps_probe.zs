version "4.14"

// Paired probe for Doomerfall's footsteps (test only; tools/footsteps/run_footsteps.py packs it into its own pk3 and
// runs UZDoom with +dd_footstep_log 1, so dd_footsteps.cpp logs every step as "DDSTEP step <ground> clip <n> ...").
// The probe walks the player as Doom's MovePlayer would (a forward thrust each tic, turning slowly so walls rarely stop
// it) and marks each phase with "FSTEST <phase> begin|end tic=<maptime> moved=<distance>", so the script can count
// the steps of each phase against the distance:
//   stand, walk, stand2, run, jump (one jump from standing), then by mode:
//   town:     search Daggerfall's path tile (DD_PlayerFlags 8) near the start and walk there ("path"), then press Use
//             at the given building door and walk inside ("inside");
//   dungeon:  press Use at the given dungeon door and walk inside ("inside");
//   water:    search Daggerfall's water tile (flag 2) near the given offset and walk/swim there ("water").
// Ends with "FSTEST done".
class FSTest : StaticEventHandler
{
	const Mode = "@MODE@";
	static const double DOOR[] = { @DOOR@ };	// x, y, z, nx, ny of the door to use (town and dungeon modes)
	const WaterDX = @WATER_DX@;
	const WaterDY = @WATER_DY@;
	const WalkMove = 6400;	// Doom's walking forwardmove (0x19 << 8)
	const RunMove = 12800;	// running (0x32 << 8)
	const Leg = 35 * 4;		// tics of each walk or run

	int phase, t, stage;
	bool finished;
	Vector3 start, from;
	Vector2 search;

	bool Grounded(PlayerPawn mo) { return mo.pos.z <= mo.floorz || mo.bOnMobj; }
	bool Inside() { return level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01"; }

	void Mark(String name, PlayerPawn mo, bool begin)
	{
		if (begin) from = mo.pos;
		Console.Printf("FSTEST %s %s tic=%d moved=%.1f flags=%d map=%s z-floor=%.1f water=%d", name, begin ? "begin" : "end", level.maptime,
			(mo.pos.xy - from.xy).Length(), Actor.DD_PlayerFlags(), level.MapName, mo.pos.z - mo.floorz, mo.waterlevel);
	}

	// One tic of walking or running, turning 1.5 degrees a tic. Returns the distance walked this tic is not needed:
	// "moved" in the end mark is the straight distance; the script uses the path length it sums from "FSPOS" lines.
	void Walk(PlayerPawn mo, int move)
	{
		double fm, sm, fr, mf;
		mo.angle += 1.5;
		[fm, sm] = mo.TweakSpeeds(move, 0);
		[fr, mf] = mo.GetFriction();
		if (Grounded(mo) || mo.waterlevel >= 2) mo.ForwardThrust(fm * mo.Speed / 256 * mf, mo.angle);
	}

	void MoveTo(PlayerPawn mo, Vector2 at)
	{
		mo.SetOrigin((at, mo.GetZAt(at.x, at.y, 0, GZF_ABSOLUTEPOS)), false);
		mo.vel = (0, 0, 0);
	}

	// stand, walk, stand2, run, jump: stage 0..4 of a cycle at the current spot, prefixed with the spot's name.
	// Returns true when the cycle is over.
	bool Cycle(PlayerInfo p, PlayerPawn mo, String spot, bool full)
	{
		static const String names[] = { "stand", "walk", "stand2", "run", "jump" };
		static const int lengths[] = { 70, Leg, 70, Leg, 70 };
		int last = full ? 4 : 1;
		if (stage > last) return true;
		if (t == 1) Mark(spot .. "-" .. names[stage], mo, true);
		if (stage == 1) Walk(mo, WalkMove);
		if (stage == 3) Walk(mo, RunMove);
		if (stage == 4 && t < 4) p.cmd.buttons |= BT_JUMP;
		if (stage == 0 || stage == 2) mo.vel.xy = (0, 0);
		if (t % 4 == 0) Console.Printf("FSPOS %.1f %.1f", mo.pos.x, mo.pos.y);
		if (t >= lengths[stage])
		{
			Console.Printf("FSPOS %.1f %.1f", mo.pos.x, mo.pos.y);
			Mark(spot .. "-" .. names[stage], mo, false);
			stage++; t = 0;
		}
		return stage > last;
	}

	void Next() { phase++; t = 0; stage = 0; }

	override void WorldTick()
	{
		if (finished) return;
		let p = players[consoleplayer];
		let mo = p.mo;
		if (!mo) return;
		mo.bNOTARGET = true;
		p.cheats |= CF_GODMODE;
		t++;
		switch (phase)
		{
		case 0:	// Daggerfall's character is in, the player stands on the ground
			if (Actor.DD_SheetStat(0) < 0 || !Grounded(mo) || t < 140 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { if (t > 35 * 60 && t % 350 == 0) Console.Printf("FSTEST waiting for Daggerfall"); return; }
			start = mo.pos;
			Console.Printf("FSTEST start at %.0f %.0f %.0f map=%s flags=%d", start.x, start.y, start.z, level.MapName, Actor.DD_PlayerFlags());
			Next();
			if (Mode == "water" || Mode == "shallow") phase = 10;
			if (Mode == "dungeon") phase = 20;
			if (Mode == "building") phase = 4;	// straight to the door (an open home's greeting box holds Doom, so other doors are tried)
			return;
		case 1:	// the full cycle at the start
			if (Cycle(p, mo, "start", true)) Next();
			return;
		case 2:	// find a path tile near the start: 64 units apart, each spot held 24 tics (Daggerfall sees a move late)
			if (t == 1 && DOOR.Size() >= 5) start.xy = (DOOR[0] + DOOR[3] * 96, DOOR[1] + DOOR[4] * 96);	// the town's streets, not the wilderness start
			if (t > 24 * 200) { Console.Printf("FSTEST no path tile found"); phase = 4; t = 0; return; }
			if (t % 24 != 0) { mo.vel = (0, 0, 0); return; }
			if (t > 24 && (Actor.DD_PlayerFlags() & 8)) { Console.Printf("FSTEST path tile at %.0f %.0f", mo.pos.x, mo.pos.y); Next(); return; }
			{
				int k = t / 24, ring = 1;
				while ((2 * ring + 1) * (2 * ring + 1) <= k) ring++;
				int side = 2 * ring + 1, i = k % (side * side);
				MoveTo(mo, start.xy + ((i % side - ring) * 64, (i / side - ring) * 64));
			}
			return;
		case 3:	// walk on the path tile: short legs, so the walk stays on the street
			if (Cycle(p, mo, "path", false)) Next();
			return;
		case 4:	// to the building door, Use
			if (DOOR.Size() < 5) { Finish(); return; }
			if (t < 10) { Vector2 n = (DOOR[3], DOOR[4]); MoveTo(mo, (DOOR[0] + n.x * 48, DOOR[1] + n.y * 48)); mo.angle = atan2(-n.y, -n.x); return; }
			if (t == 10) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (Inside() && t > 20) { Console.Printf("FSTEST inside map=%s", level.MapName); Next(); return; }
			if (t > 35 * 90) { Console.Printf("FSTEST door did not open"); Finish(); }
			return;
		case 5:	// settle, then walk inside
			if (t < 70 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return;
			Next();
			return;
		case 6:
			if (Cycle(p, mo, "inside", true)) Finish();
			return;
		case 10:	// find Daggerfall's water tile near the offset (as tools/outdoor_water/swim_probe.zs)
			if (t == 1) { search = start.xy + (WaterDX, WaterDY); MoveTo(mo, search); }
		{
			// shallow: only Daggerfall's shallow-water tiles (flag 16), over a wider 31x31 grid 96 units apart, 12 tics a spot
			bool shallow = Mode == "shallow";
			int hold = shallow ? 12 : 24, side = shallow ? 31 : 9, gap = shallow ? 96 : 64;
			if (t > hold * side * side + 70) { Console.Printf("FSTEST water never found flags=%d", Actor.DD_PlayerFlags()); Finish(); return; }
			if (t < 35 || t % hold != 0) return;
			if (!(Actor.DD_PlayerFlags() & (shallow ? 16 : 18)) || !Grounded(mo))
			{
				int w = (t / hold) % (side * side);
				MoveTo(mo, search + ((w % side - side / 2) * gap, (w / side - side / 2) * gap));
				return;
			}
		}
			Console.Printf("FSTEST water found at %.0f %.0f swimming=%d", mo.pos.x, mo.pos.y, Actor.DD_OutdoorSwimming());
			Next();
			return;
		case 11:
			if (Cycle(p, mo, "water", false)) Finish();
			return;
		case 20:	// the full cycle in town first, then the dungeon door
			if (Cycle(p, mo, "start", true)) { phase = 4; t = 0; stage = 0; }
			return;
		}
	}

	void Finish() { Console.Printf("FSTEST done"); finished = true; }
}
