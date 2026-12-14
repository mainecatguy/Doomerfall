version "4.10"

// Test only (dungeon_air.py): Doom's map at listed points, with no body at all. Does nothing unless a DFXCOLUMN lump is
// loaded. Lump lines: "Q x y" (a point) or "B x y r" (every line crossing the box of half-width r around x,y).
// Q answer:  DFXC <index> <sector> <floor z> <ceiling z> then <bottom> <top> <control sector> per solid 3D floor.
// B answer:  one DFXS <box index> <line> <side> <x> <y> <sector> <floor> <ceiling> [3D floors] per side of each line,
//            at the line's point nearest the box's centre (where P_LineOpening reads it) moved 0.5 into that side, and
//            the sector's planes are read there too (the model's column is read at the same point).
//            A one-sided line's back is "-1" (outside the map).

class DFColumnProbe : EventHandler
{
	const PerTic = 4000;
	Array<double> qx, qy, qr;
	int at, wait;
	bool active;

	override void WorldLoaded(WorldEvent e)
	{
		int lump = Wads.CheckNumForName("DFXCOLUMN", Wads.ns_global);
		if (lump < 0 || e.IsSaveGame) return;
		Array<String> lines;
		Wads.ReadLump(lump).Split(lines, "\n");
		for (int i = 0; i < lines.Size(); i++)
		{
			Array<String> p;
			lines[i].Split(p, " ");
			if (p.Size() < 3 || (p[0] != "Q" && p[0] != "B")) continue;
			qx.Push(p[1].ToDouble()); qy.Push(p[2].ToDouble()); qr.Push(p[0] == "B" ? p[3].ToDouble() : -1);
		}
		Console.Printf("DFXSTART %d", qx.Size());
		active = true;
		wait = 5;
	}

	static String Column(Sector s, Vector2 v)
	{
		String row = String.Format("%d %.2f %.2f", s.Index(), s.floorplane.ZatPoint(v), s.ceilingplane.ZatPoint(v));
		for (int i = 0; i < s.Get3DFloorCount(); i++)
		{
			F3DFloor ff = s.Get3DFloor(i);
			if ((ff.flags & F3DFloor.FF_EXISTS) && (ff.flags & F3DFloor.FF_SOLID))
				row = row .. String.Format(" %.2f %.2f %d", ff.bottom.ZatPoint(v), ff.top.ZatPoint(v), ff.model ? ff.model.Index() : -1);
		}
		return row;
	}

	override void WorldTick()
	{
		if (!active) return;
		if (wait > 0) { wait--; return; }
		for (int n = 0; n < PerTic && at < qx.Size(); n++, at++)
		{
			Vector2 c = (qx[at], qy[at]);
			if (qr[at] < 0) { Console.Printf("DFXC %d %s", at, Column(Level.PointInSector(c), c)); continue; }
			let it = BlockLinesIterator.CreateFromPos((c.x, c.y, 0), 1, qr[at]);
			while (it.Next())
			{
				Line l = it.CurLine;
				double r = qr[at];
				if (max(l.v1.p.x, l.v2.p.x) <= c.x - r || min(l.v1.p.x, l.v2.p.x) >= c.x + r || max(l.v1.p.y, l.v2.p.y) <= c.y - r || min(l.v1.p.y, l.v2.p.y) >= c.y + r) continue;
				if (Level.BoxOnLineSide(c, r, l) != -1) continue; // as PIT_CheckLine: bounding boxes overlap and the line crosses
				Vector2 d = l.delta;
				double t = clamp(((c - l.v1.p) dot d) / (d dot d), 0, 1);
				Vector2 p = l.v1.p + d * t;
				Vector2 nrm = (d.y, -d.x).Unit() * 0.5; // toward the front side
				Vector2 fp = p + nrm, bp = p - nrm;
				// Read at the same point as the model's column, so a steep plane does not count as a difference.
				Console.Printf("DFXS %d %d 0 %.3f %.3f %s", at, l.Index(), fp.x, fp.y, Column(l.frontsector, fp));
				Console.Printf("DFXS %d %d 1 %.3f %.3f %s", at, l.Index(), bp.x, bp.y, l.backsector ? Column(l.backsector, bp) : "-1");
			}
		}
		if (at >= qx.Size()) { active = false; Console.Printf("DFXDONE"); }
	}
}
