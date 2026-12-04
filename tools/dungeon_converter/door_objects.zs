version "4.10"

// [DoomDaggerfall] Hinged Daggerfall doors. Active only on a converted map (MAP01 with DFPOINTS and DFDOORS lumps).
// Timing follows DaggerfallActionDoor: 90 degrees in 1.5 s, linear, stays open until used again.

// [Doomerfall] A converted dungeon's lumps: from the current map's cache file on a dungeon converted during play
// (dd_treadmill.cpp), otherwise from the loaded packages, as before.
class DFDungeonData
{
	clearscope static bool OnDungeonMap()
	{
		return Actor.DD_InRuntimeDungeon() || (level.MapName ~== "MAP01" && Wads.CheckNumForName("DFPOINTS", Wads.ns_global) >= 0);
	}

	clearscope static String Read(String name)
	{
		if (Actor.DD_InRuntimeDungeon()) return Actor.DD_RuntimeDungeonLump(name);
		int lump = name == "DFPOINTS" ? Wads.CheckNumForName(name, Wads.ns_global) : Wads.CheckNumForFullName(name);
		return lump >= 0 ? Wads.ReadLump(lump) : "";
	}
}

class DFDoorVisual : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY +NOINTERACTION +INTERPOLATEANGLES +DONTSPLASH Radius 24; Height 70; }
	States { Spawn: DFDR A -1 Bright; Stop; }
}

// One link of the door's collision row. Always stops hitscans and projectiles, as Daggerfall's rays and missiles
// still hit an open door's trigger collider. Solid to movement in every pose, unless a body is inside it (see UpdateBlocking).
class DFDoorBlocker : Actor
{
	DFDoor door;
	Default
	{
		Radius 2.25; Height 66; Health 1000000; Mass 1000000;
		+SOLID +SHOOTABLE +NOGRAVITY +NOBLOOD +INVULNERABLE +NORADIUSDMG +NOTAUTOAIMED +NEVERTARGET
		+DONTTHRUST +NOTELEPORT +DONTRIP +DONTSPLASH +CANTSEEK
		RenderStyle "None";
	}
	States { Spawn: TNT1 A -1; Stop; }
	override bool Used(Actor user) { return door && door.TryUse(user); }
}

// The Daggerfall action record on a door. DFDoor.Toggle and TryUse call it in DaggerfallActionDoor's order. See action_objects.zs.
class DFDoorListener : Actor
{
	virtual bool IsFirstDoorText() { return false; }	// a DoorText record (99) not yet activated: it runs before the lock check
	virtual bool HoldsForWarning() { return false; }	// that first activation shows a warning and leaves the door shut
	virtual void DoorTrigger(Actor user) {}			// ExecuteActionOnToggle: the player toggled the door
	virtual void DirectTrigger(Actor user) {}		// PlayerActivate's direct trigger, after the door's own handling
}

class DFDoor : Actor
{
	DFDoorListener listener;

	const SWING = 90.0;				// DaggerfallActionDoor.OpenAngle -90 is counterclockwise from above
	const RATE = 90.0 / (1.5 * 35);	// OpenDuration 1.5 s

	Array<DFDoorBlocker> links;
	Array<double> linkX;			// each link's place along the leaf
	bool leafAlongY;				// the leaf runs along the model's Y axis (rowY is then the row's X)
	DFDoorVisual visual;
	String visualName;			// a class named by model (runtime dungeons), in place of the slot number
	double pivotX, pivotY, pivotZ, closedAngle, swung, rowY, centerX, centerY, bottom, top, linkRadius;
	double swingDir;				// 1 unless a city gate leaf opens the other way
	int moving;
	int startingLock, loadId;	// Daggerfall's starting lock value and Daggerfall Unity LoadID (0 in older maps)
	int lockValue;				// the live lock, as DaggerfallActionDoor.CurrentLockValue: 0 unlocked, 20 or more magically held
	bool stalled, sightOpen;
	bool solidWhenOpen;			// city gates: also held by any solid actor in the swing, not only by bodies
	bool thinLinks;				// dungeon doors (set before Setup): links follow the thin leaf (LinkSize, LinkCount). City gates
								// and doors from saves made before this field keep square links until Relink.
	bool passable;				// links are currently non-solid to movement, because a body is inside them
	int checkPhase;				// spreads the idle overlap check over the tics of a second
	Array<int> sightSectors;	// control sectors of the see-blocking 3D floors in this doorway
	Array<double> sightTops;

	Default { +NOBLOCKMAP +NOSECTOR +NOGRAVITY +NOINTERACTION RenderStyle "None"; }
	States { Spawn: TNT1 A -1; Stop; }

	vector2 ToWorld(double x, double y, double angle)
	{
		double c = cos(angle), s = sin(angle);
		return (pivotX + x * c - y * s, pivotY + x * s + y * c);
	}

	void Setup(int slot, double px, double py, double pz, double angle, double x0, double x1, double y0, double y1, double z0, double z1)
	{
		pivotX = px; pivotY = py; pivotZ = pz; closedAngle = angle; swingDir = 1;
		centerX = (x0 + x1) / 2; centerY = (y0 + y1) / 2; rowY = centerY;
		bottom = pz + z0; top = pz + z1;
		MakeLinks(x0, x1, y0, y1);
		class<Actor> kind = visualName.Length() ? visualName : String.Format("DFDoorVisual%d", slot); // generated per model by DoorExport.cs
		visual = DFDoorVisual(Spawn(kind, (px, py, pz), NO_REPLACE));
		checkPhase = abs(int(px) + int(py)) % 35;
		Place(false);
	}

	// A row of square links down the long side of the model's footprint, as thick as its short side. Most door models
	// run along their X axis, some (55006, 55011, 55030, ...) along Y: laying those along X made one square as wide as
	// the door that filled the doorway it had just opened.
	void MakeLinks(double x0, double x1, double y0, double y1)
	{
		leafAlongY = y1 - y0 > x1 - x0;
		double start = leafAlongY ? y0 : x0, length = leafAlongY ? y1 - y0 : x1 - x0;
		rowY = leafAlongY ? centerX : centerY;
		linkRadius = (leafAlongY ? x1 - x0 : y1 - y0) / 2;
		double span = length - 2 * linkRadius;
		int count = LinkCount(x0, x1, y0, y1, thinLinks);
		linkX.Clear();
		links.Clear();
		for (int i = 0; i < count; i++)
		{
			linkX.Push(start + linkRadius + (count > 1 ? span * i / (count - 1) : 0));
			let link = DFDoorBlocker(Spawn("DFDoorBlocker", (pivotX, pivotY, bottom), NO_REPLACE));
			link.door = self;
			link.A_SetSize(linkRadius, top - bottom, false);
			links.Push(link);
		}
	}

	// Thin links (dungeon doors) stand one half thickness apart along the leaf. They shrink away from the axes
	// (LinkSize), and neighbours stay overlapping at every swing angle only up to about 1.66 x the half thickness apart
	// (worst near 22.5 degrees); one half thickness apart also keeps the notches between them at most half the leaf deep.
	// Square links (city gates) keep their full size and stand up to one leaf thickness apart.
	static int LinkCount(double x0, double x1, double y0, double y1, bool thin)
	{
		bool alongY = y1 - y0 > x1 - x0;
		double half = (alongY ? x1 - x0 : y1 - y0) / 2, length = alongY ? y1 - y0 : x1 - x0;
		return int(ceil((length - 2 * half) / ((thin ? 1 : 2) * half))) + 1;
	}

	// A dungeon door from an older save holds links laid out the old way (wide squares across a leaf along Y, or the
	// older square row): build them again, thin, where the leaf is.
	void Relink(double x0, double x1, double y0, double y1)
	{
		if (thinLinks && leafAlongY == (y1 - y0 > x1 - x0) && links.Size() == LinkCount(x0, x1, y0, y1, true)) return;
		thinLinks = true;
		foreach (link : links) if (link) link.Destroy();
		MakeLinks(x0, x1, y0, y1);
		passable = false;
		Place(false);
		UpdateBlocking();
	}

	// Doom's bodies are squares that never turn. A square link reaches r * (|cos| + |sin|) across a leaf at this angle,
	// so it is shrunk to reach exactly the leaf's half thickness: a diagonal open leaf then stands no further into its
	// doorway than the real thin leaf does. City gates (thinLinks false) keep full-size links.
	double LinkSize(double angle) { return thinLinks ? linkRadius / (abs(cos(angle)) + abs(sin(angle))) : linkRadius; }

	vector2 LinkAt(int i, double angle)
	{
		return leafAlongY ? ToWorld(rowY, linkX[i], angle) : ToWorld(linkX[i], rowY, angle);
	}

	void Place(bool interpolate)
	{
		double angle = closedAngle + swung * swingDir;
		double size = LinkSize(angle);
		for (int i = 0; i < links.Size(); i++)
		{
			vector2 at = LinkAt(i, angle);
			if (links[i].radius != size) links[i].A_SetSize(size, top - bottom, false);
			links[i].SetOrigin((at.x, at.y, bottom), false);
		}
		vector2 middle = ToWorld(centerX, centerY, angle);
		visual.SetOrigin((middle.x, middle.y, pivotZ), interpolate);
		visual.angle = angle;
		if (!interpolate) visual.ClearInterpolation();
	}

	void SetupSight(int control)
	{
		let it = level.CreateSectorTagIterator(control);
		int s;
		while ((s = it.Next()) >= 0)
		{
			sightSectors.Push(s);
			sightTops.Push(level.Sectors[s].CenterCeiling());
		}
	}

	// A closed door blocks sight. Any other position does not.
	void SetSightOpen(bool open)
	{
		if (sightOpen == open) return;
		sightOpen = open;
		for (int i = 0; i < sightSectors.Size(); i++)
		{
			Sector s = level.Sectors[sightSectors[i]];
			double dest = open ? s.CenterFloor() : sightTops[i];
			s.MoveCeiling(100000, dest, -1, open ? -1 : 1, false);
		}
	}

	// Open doors are solid (owner decision 2026-11-24, unlike DaggerfallActionDoor.MakeTrigger, which lets bodies walk
	// through an open or moving door). A swinging door never enters a body (see Tick), so a body is inside the links only
	// if it was put there, for example spawned or teleported. Doom cannot push it out, and a solid link would hold it
	// fast, so the links stay non-solid until no body overlaps them.
	void UpdateBlocking()
	{
		bool want = !Clear(swung, true);
		if (want == passable) return;
		passable = want;
		foreach (link : links) link.bSOLID = !want;
	}

	// True when the door row at this swing would not overlap any solid actor, or only any player or monster.
	bool Clear(double next, bool bodiesOnly = false)
	{
		double angle = closedAngle + next * swingDir;
		double size = LinkSize(angle);
		for (int i = 0; i < links.Size(); i++)
		{
			vector2 at = LinkAt(i, angle);
			let it = BlockThingsIterator.CreateFromPos(at.x, at.y, bottom, top - bottom, linkRadius, false);
			while (it.Next())
			{
				Actor t = it.thing;
				if (!t.bSOLID || t is "DFDoorBlocker") continue;
				if (bodiesOnly && !t.player && !t.bISMONSTER) continue;
				double tr = t.DD_MoveRadius();	// door leaves are level geometry: monsters squeeze past them (narrower on Daggerfall maps)
				if (abs(t.pos.x - at.x) >= tr + size || abs(t.pos.y - at.y) >= tr + size) continue;
				if (t.pos.z >= top || t.pos.z + t.height <= bottom) continue;
				return false;
			}
		}
		return true;
	}

	bool IsShut() { return swung <= 0 && moving == 0; }
	bool IsFullyOpen() { return swung >= SWING && moving == 0; }	// DaggerfallActionDoor.IsOpen

	// The player pressed Use on the door: DaggerfallActionDoor.ToggleDoor(true), then PlayerActivate's direct trigger.
	bool TryUse(Actor user)
	{
		if (user.pos.z >= top || user.pos.z + user.height <= bottom) return false;	// another floor
		Toggle(user);
		if (listener) listener.DirectTrigger(user);
		return true;
	}

	// DaggerfallActionDoor.ToggleDoor(activatedByPlayer: true), in Daggerfall's order. Nothing while moving. Closing runs
	// the door trigger. Opening: a first-activation DoorText record runs first, then the lock check, then the door
	// trigger, then the swing. A shut locked door stays shut and Daggerfall is asked about the player's attempt
	// (its label or the lockpicking minigame). A lockpick hit comes back here with the lock cleared.
	// Locks hold only while Daggerfall is attached, so a converted map played alone never has a door nobody can open.
	void Toggle(Actor user)
	{
		if (moving != 0 && !stalled) return;
		bool opening = stalled ? moving < 0 : swung <= 0;
		if (!opening)
		{
			if (listener) listener.DoorTrigger(user);
			StartSwing(-1);
			return;
		}
		bool text = listener && listener.IsFirstDoorText() && user == players[consoleplayer].mo;
		if (text)
		{
			// As DaggerfallActionDoor.Open: the first use only warns. Without Daggerfall nobody shows it, so it opens.
			bool warns = listener.HoldsForWarning() && DFDoorHandler.LocksHold();
			listener.DoorTrigger(user);
			if (warns) return;
		}
		if (lockValue > 0 && IsShut() && DFDoorHandler.LocksHold())
		{
			EventHandler.SendNetworkEvent(String.Format("dfdoor_ask:%d:%d", loadId, lockValue));
			return;
		}
		if (!text && listener) listener.DoorTrigger(user);
		StartSwing(1);
	}

	// Starts the door moving: 1 opens, -1 closes. A stalled door turns back.
	void StartSwing(int dir)
	{
		if (moving != 0 && !stalled) return;	// the door trigger already moved it
		moving = dir;
		stalled = false;
		UpdateBlocking();
		A_StartSound(dir > 0 ? "doors/dr1_open" : "doors/dr1_clos", CHAN_BODY);
	}

	// Open or close not by the player (no door trigger, no lock check); nothing if already there or moving.
	// True when the door started moving.
	bool ActionSet(bool open)
	{
		if (moving != 0 || (swung > 0) == open) return false;
		StartSwing(open ? 1 : -1);
		return true;
	}

	// An action record of this type ran on this door: DaggerfallAction's LockDoor (16), UnlockDoor (17), OpenDoor (18)
	// and CloseDoor (20).
	void RunAction(int type)
	{
		switch (type)
		{
			case 16: if (lockValue <= 0) lockValue = 16; break;	// Daggerfall's value
			case 17: lockValue = 0; break;
			case 18: if (!IsFullyOpen()) { lockValue = 0; ActionSet(true); } break;
			case 20: if (IsFullyOpen()) { ActionSet(false); lockValue = startingLock; } break;
		}
	}

	override void Tick()
	{
		if (isFrozen()) return;
		if (moving != 0)
		{
			double next = clamp(swung + moving * RATE, 0.0, SWING);
			// A door that would swing into a body waits, without pushing, and goes on once the way is clear.
			// Using it while it waits sends it back. Ordinary doors ignore solid props; city gates are held by them too.
			stalled = !Clear(next, !solidWhenOpen);
			if (!stalled)
			{
				swung = next;
				Place(true);
				SetSightOpen(swung > 0);
				if (swung <= 0 || swung >= SWING) moving = 0;
			}
		}
		if (passable || level.maptime % 35 == checkPhase) UpdateBlocking();
	}
}

class DFDoorHandler : EventHandler
{
	Array<DFDoor> doors;
	// The link layout this map's doors were built or checked with. Older saves and snapshots hold a smaller number (0
	// before this field existed), so their doors are checked by Relink once on the first tick.
	const LINK_LAYOUT = 2;
	int linkLayout;

	// True while Daggerfall is attached (dd_bridge.cpp sets dd_bridge_session). Without it nobody can answer a locked
	// door, so locks do not hold.
	static bool LocksHold()
	{
		let v = CVar.FindCVar("dd_bridge_session");
		return v && v.GetBool();
	}

	DFDoor Find(int id)
	{
		if (id != 0) foreach (d : doors) if (d && d.loadId == id) return d;
		return null;
	}

	// Daggerfall's door answers (dd_doors.cpp), and the lockpicking minigame's result:
	//   "dflp_result:<id>:hit"     the minigame hit with Daggerfall's chance: unlock the door and toggle it as the player
	//   "dfdoor_open:<id>"         unlock and open it, not as the player's toggle (Castle Daggerfall's foyer doors)
	override void NetworkProcess(ConsoleEvent e)
	{
		Array<String> f;
		e.Name.Split(f, ":");
		if (f.Size() < 2) return;
		DFDoor door = Find(f[1].ToInt());
		if (!door) return;
		if (f[0] == "dflp_result" && f.Size() > 2 && f[2] == "hit" && door.lockValue > 0 && door.IsShut() && e.Player >= 0 && playeringame[e.Player])
		{
			door.lockValue = 0;
			door.Toggle(players[e.Player].mo); // DaggerfallActionDoor.AttemptLockpicking: CurrentLockValue = 0, then ToggleDoor(true)
		}
		else if (f[0] == "dfdoor_open" && door.lockValue > 0 && door.IsShut())
		{
			door.lockValue = 0;
			door.ActionSet(true);
		}
	}

	// [Doomerfall] The location record keeps each door open or closed (dd_treadmill.cpp): "<stamp> <hex>", one bit per
	// door in DFDOORS order, a moving door at the end it is heading to. The stamp hashes DFDOORS, so open bits made from
	// another conversion are dropped and the doors reset.
	// An optional third field keeps every live lock that differs from the door's starting lock (picked, a lever's unlock
	// or lock, the Castle Daggerfall foyer) as "<LoadID>.<lock>" entries joined by ",". LoadIDs are Daggerfall's own door
	// ids, so these survive a new conversion. Every door starts the map at its starting lock (WorldLoaded).
	static int Stamp()
	{
		String text = DFDungeonData.Read("DFDOORS");
		if (!text.Length()) return 0;
		int h = -2128831035;	// FNV-1a
		for (int i = 0; i < int(text.Length()); i++) h = (h ^ text.ByteAt(i)) * 16777619;
		return h | 1;
	}

	static String Distill()
	{
		int stamp = Stamp(), n = 0, nibble = 0;
		String bits = "", locks = "";
		let it = ThinkerIterator.Create("DFDoor");
		DFDoor d;
		while (stamp && (d = DFDoor(it.Next())))
		{
			if (d.moving != 0 ? d.moving > 0 : d.swung > 0) nibble |= 1 << (n & 3);
			if (d.loadId != 0 && d.lockValue != d.startingLock) locks.AppendFormat("%s%d.%d", locks.Length() ? "," : "", d.loadId, d.lockValue);
			if ((++n & 3) == 0) { bits.AppendFormat("%x", nibble); nibble = 0; }
		}
		if (n & 3) bits.AppendFormat("%x", nibble);
		if (!n) return "";
		return locks.Length() ? String.Format("%08x %s %s", stamp, bits, locks) : String.Format("%08x %s", stamp, bits);
	}

	// Applies a record to a freshly built map: the doors opened, or -1 when the stamp differs (open bits are dropped, the
	// locks still apply). An action keeps its own reset state.
	static int Restore(String record)
	{
		Array<String> f, locks;
		record.Split(f, " ");
		if (f.Size() < 2) return -1;
		if (f.Size() > 2) f[2].Split(locks, ",");
		bool same = f[0] == String.Format("%08x", Stamp());
		int n = 0, open = 0, changed = 0;
		let it = ThinkerIterator.Create("DFDoor");
		DFDoor d;
		while (d = DFDoor(it.Next()))
		{
			if (same)
			{
				bool want = (n >> 2) < int(f[1].Length()) && (f[1].Mid(n >> 2, 1).ToInt(16) >> (n & 3)) & 1;
				d.moving = 0; d.stalled = false; d.swung = want ? d.SWING : 0;
				d.Place(false); d.SetSightOpen(want); d.UpdateBlocking();
				if (want) open++;
			}
			String key = String.Format("%d.", d.loadId);
			if (d.loadId != 0) foreach (entry : locks)
				if (entry.Left(key.Length()) == key) { d.lockValue = entry.Mid(key.Length()).ToInt(); changed++; }
			n++;
		}
		if (locks.Size()) Console.PrintfEx(PRINT_HIGH | PRINT_NONOTIFY | PRINT_NOCONSOLE, "DFDOORS locks from the record: %d of %d doors differ from their starting lock", changed, n); // log only
		return same ? open : -1;
	}

	// Doors restored from an older save or snapshot keep their links: match each to its DFDOORS line and check them.
	// The engine does not call WorldLoaded on a map handler restored from a save, so the first tick does it.
	override void WorldTick()
	{
		if (linkLayout == LINK_LAYOUT) return;
		linkLayout = LINK_LAYOUT;
		if (DFDungeonData.OnDungeonMap()) Relink();
	}

	static void Relink()
	{
		Array<String> lines;
		DFDungeonData.Read("DFDOORS").Split(lines, "\n", TOK_SKIPEMPTY);
		Array<DFDoor> found;	// collected first: Relink destroys and spawns thinkers, which breaks a running iterator
		let it = ThinkerIterator.Create("DFDoor");
		DFDoor next;
		while (next = DFDoor(it.Next())) found.Push(next);
		foreach (d : found)
		{
			foreach (text : lines)
			{
				Array<String> f;
				text.Split(f, " ", TOK_SKIPEMPTY);
				if (f.Size() < 11 || abs(f[1].ToDouble() - d.pivotX) > 0.01 || abs(f[2].ToDouble() - d.pivotY) > 0.01
					|| abs(f[3].ToDouble() - d.pivotZ) > 0.01 || abs(f[4].ToDouble() - d.closedAngle) > 0.01) continue;
				d.Relink(f[5].ToDouble(), f[6].ToDouble(), f[7].ToDouble(), f[8].ToDouble());
				break;
			}
		}
	}

	override void WorldLoaded(WorldEvent e)
	{
		if (e.IsSaveGame || e.IsReopen || !DFDungeonData.OnDungeonMap()) return;
		DFStartPlace.Place();	// before the doors, so their links are not counted as blocking the start
		linkLayout = LINK_LAYOUT;	// doors spawned below are laid out by Setup
		String body = DFDungeonData.Read("DFDOORS");
		if (!body.Length()) return;
		Array<String> lines;
		body.Split(lines, "\n", TOK_SKIPEMPTY);
		Array<DFDoor> spawned;
		foreach (text : lines)
		{
			Array<String> f;
			text.Split(f, " ", TOK_SKIPEMPTY);
			if (f.Size() < 11) continue;
			let door = DFDoor(Actor.Spawn("DFDoor", (f[1].ToDouble(), f[2].ToDouble(), f[3].ToDouble()), NO_REPLACE));
			if (f[0].Left(1) == "_") door.visualName = "DFDoorVisual" .. f[0];
			door.thinLinks = true;
			door.Setup(f[0].ToInt(), f[1].ToDouble(), f[2].ToDouble(), f[3].ToDouble(), f[4].ToDouble(),
				f[5].ToDouble(), f[6].ToDouble(), f[7].ToDouble(), f[8].ToDouble(), f[9].ToDouble(), f[10].ToDouble());
			if (f.Size() > 11) door.swingDir = f[11].ToDouble();
			if (f.Size() > 13) { door.startingLock = f[12].ToInt(); door.loadId = f[13].ToInt(); }
			door.lockValue = door.startingLock; // the location record brings later changes (Restore)
			spawned.Push(door);
			doors.Push(door);
		}
		// "DC <door> <control>" lines in DFPOINTS link each door to its sight-blocking control sectors.
		Array<String> points;
		DFDungeonData.Read("DFPOINTS").Split(points, "\n", TOK_SKIPEMPTY);
		int linked = 0;
		foreach (text : points)
		{
			if (text.Left(3) != "DC ") continue;
			Array<String> f;
			text.Split(f, " ");
			int index = f[1].ToInt();
			if (index < spawned.Size()) { spawned[index].SetupSight(f[2].ToInt()); linked++; }
		}
		{ let dbg = CVar.FindCVar("dd_debugmessages"); Console.PrintfEx((dbg && dbg.GetBool()) ? PRINT_HIGH : PRINT_HIGH | PRINT_NONOTIFY | PRINT_NOCONSOLE, "DFDOORS spawned %d, sight links %d", spawned.Size(), linked); } // diagnostics: on screen only with dd_debugmessages
	}
}

// [Doomerfall] The player's start on a converted dungeon. The map thing's height is relative to the floor of the sector
// Doom finds at spawn, and that can be another layer than the converter meant (a neighbouring sector, or a 3D floor near
// the base; Scourg Barrow started the player inside a slab). DFPOINTS "S <node> <x> <y> <floor>" holds the start spot
// and its intended absolute floor: a player on that spot is put on that floor. If the body does not fit there, or the S
// line is for another spot (or missing), the player's own height is used and, when it has no room, the nearest spot
// where the body stands, on the same layer first; the move is logged. Runs once from DFDoorHandler.WorldLoaded on a new
// map visit only (not for saves or reopened maps), wherever the player is at that moment.
class DFStartPlace play
{
	const NoFloor = -1e9;
	const SearchRadius = 512;
	const RingStep = 8;

	static void Place()
	{
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			let mo = players[i].mo;
			if (!playeringame[i] || !mo) continue;
			bool pickup = mo.bPickup;
			mo.bPickup = false;	// the probes call CheckPosition, which would collect any item they overlap
			PlaceOne(mo);
			mo.bPickup = pickup;
		}
	}

	static void PlaceOne(Actor mo)
	{
		Vector3 spawn = mo.pos;
		double wantZ = spawn.z;
		Array<String> lines;
		DFDungeonData.Read("DFPOINTS").Split(lines, "\n", TOK_SKIPEMPTY);
		if (lines.Size() && lines[0].Left(2) == "S ")
		{
			Array<String> f;
			lines[0].Split(f, " ", TOK_SKIPEMPTY);
			// An S line for another spot (an older map, or a converter that puts the start elsewhere) is not used.
			if (f.Size() >= 5 && abs(f[2].ToDouble() - spawn.x) <= 1 && abs(f[3].ToDouble() - spawn.y) <= 1) wantZ = f[4].ToDouble();
		}
		double z = FloorFor(mo, spawn.xy, wantZ);
		if (z > NoFloor)
		{
			Put(mo, spawn.xy, z);
			if (abs(z - spawn.z) > 0.5) Log(String.Format("DFSTART start floor %.1f (map thing gave z %.1f) at %.1f %.1f", z, spawn.z, spawn.x, spawn.y));
			return;
		}
		// Safety net: rings around the start, the start's own layer (within a step) first, then any layer.
		for (int pass = 0; pass < 2; pass++)
		{
			for (int r = RingStep; r <= SearchRadius; r += RingStep)
			{
				int samples = max(8, int(2 * M_PI * r / RingStep));
				double bestZ = NoFloor, bestDz = 1e9;
				Vector2 bestXY;
				for (int s = 0; s < samples; s++)
				{
					double a = 360.0 * s / samples;
					Vector2 xy = spawn.xy + (cos(a) * r, sin(a) * r);
					Sector sec = level.PointInSector(xy);
					for (int k = -1; k < sec.Get3DFloorCount(); k++)
					{
						double f;
						if (k < 0) f = sec.floorplane.ZatPoint(xy);
						else
						{
							F3DFloor ff = sec.Get3DFloor(k);
							if (!(ff.flags & F3DFloor.FF_EXISTS) || !(ff.flags & F3DFloor.FF_SOLID)) continue;
							f = ff.top.ZatPoint(xy);
						}
						double dz = abs(f - wantZ);
						if ((pass == 0 && dz > mo.MaxStepHeight) || dz >= bestDz) continue;
						double got = FloorFor(mo, xy, f);
						if (got > NoFloor) { bestZ = got; bestDz = dz; bestXY = xy; }
					}
				}
				if (bestZ > NoFloor)
				{
					Put(mo, bestXY, bestZ);
					Log(String.Format("DFSTART safety net: start %.1f %.1f floor %.1f has no room for the player; moved %d units to %.1f %.1f floor %.1f (%s layer)",
						spawn.x, spawn.y, wantZ, r, bestXY.x, bestXY.y, bestZ, pass == 0 ? "same" : "another"));
					return;
				}
			}
		}
		mo.SetOrigin(spawn, false);
		Log(String.Format("DFSTART safety net: no spot for the player within %d units of %.1f %.1f floor %.1f", SearchRadius, spawn.x, spawn.y, wantZ));
	}

	// The floor the player's body stands on near height z at xy, with room for the body; NoFloor if there is none.
	static double FloorFor(Actor mo, Vector2 xy, double z)
	{
		if (!level.IsPointInLevel((xy, z + 1))) return NoFloor;
		mo.SetOrigin((xy, z), false);
		FCheckPosition tm;
		if (!mo.CheckPosition(xy, false, tm) || abs(tm.floorz - z) > mo.MaxStepHeight || tm.ceilingz - tm.floorz < mo.Height) return NoFloor;
		double floor = tm.floorz;
		mo.SetOrigin((xy, floor), false);
		FCheckPosition at;
		if (!mo.CheckPosition(xy, false, at) || abs(at.floorz - floor) > 0.5 || at.ceilingz - floor < mo.Height) return NoFloor;
		return floor;
	}

	static void Put(Actor mo, Vector2 xy, double z)
	{
		mo.SetOrigin((xy, z), false);
		mo.floorz = z;
		mo.Vel = (0, 0, 0);
		mo.ClearInterpolation();
	}

	static void Log(String text)
	{
		let dbg = CVar.FindCVar("dd_debugmessages");
		Console.PrintfEx((dbg && dbg.GetBool()) ? PRINT_HIGH : PRINT_HIGH | PRINT_NONOTIFY | PRINT_NOCONSOLE, "%s", text); // diagnostics: on screen only with dd_debugmessages
	}
}
