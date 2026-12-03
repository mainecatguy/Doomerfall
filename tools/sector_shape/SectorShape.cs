// Research prototype: how much of Daggerfall's geometry converts exactly to Doom sectors?
// Usage: SectorShape [--arena2 dir] [--step 4] <dungeon name | #mapid | rmb:BLOCK.RMB> ...
// Not game code. See work/notes/20261202-221452.md.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;

readonly record struct V3(double X, double Y, double Z)
{
    public static V3 operator +(V3 a, V3 b) => new(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
    public static V3 operator -(V3 a, V3 b) => new(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
    public double Dot(V3 o) => X * o.X + Y * o.Y + Z * o.Z;
}

class Poly
{
    public V3[] P; public V3 N; public double D; public double Area; public int PlaneId; public uint Model;
    public double MinX, MinY, MaxX, MaxY; public double Planarity;
    public bool Vertical => Math.Abs(N.Z) < 1e-3;
    public double ZAt(double x, double y) => (D - N.X * x - N.Y * y) / N.Z;
    public bool Contains(double x, double y)
    {
        bool inside = false;
        for (int i = 0, j = P.Length - 1; i < P.Length; j = i++)
        {
            if ((P[i].Y > y) != (P[j].Y > y) && x < (P[j].X - P[i].X) * (y - P[i].Y) / (P[j].Y - P[i].Y) + P[i].X) inside = !inside;
        }
        return inside;
    }
}

static class Program
{
    const double Scale = 0.75;           // PlayerScale.DoomUnitsPerDaggerfallUnit today
    const double Crouch = 36 * Scale;    // smallest walkable gap (Daggerfall crouch height)
    const double Step = 20 * Scale;      // Daggerfall step height
    const int BlockSide = 2048;
    static double SampleStep = 4;
    static List<Poly> polys = new();
    static Dictionary<(long, long, long, long), int> planeIds = new();
    static List<bool> planeHorizontal = new();
    static int skippedDoors, skippedActions;

    static int Main(string[] args)
    {
        string arena2 = @"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2";
        var names = new List<string>();
        for (int a = 0; a < args.Length; a++)
        {
            if (args[a] == "--arena2") arena2 = args[++a];
            else if (args[a] == "--step") SampleStep = double.Parse(args[++a], CultureInfo.InvariantCulture);
            else names.Add(args[a]);
        }
        var blocks = new BlocksFile(Path.Combine(arena2, "BLOCKS.BSA"), FileUsage.UseMemory, true);
        var arch = new Arch3dFile(Path.Combine(arena2, "ARCH3D.BSA"), FileUsage.UseMemory, true);
        var maps = new MapsFile(Path.Combine(arena2, "MAPS.BSA"), FileUsage.UseMemory, true);
        if (names.Contains("--list-rmb"))
        {
            // Building blocks with the biggest single interior, to pick test interiors.
            var found = new List<(string, int)>();
            for (int b = 0; b < blocks.BsaFile.Count; b++)
            {
                string bn = blocks.GetBlockName(b);
                if (!bn.EndsWith(".RMB")) continue;
                var blk = blocks.GetBlock(b);
                if (blk.RmbBlock.SubRecords == null) continue;
                int most = blk.RmbBlock.SubRecords.Select(s => s.Interior.Block3dObjectRecords?.Length ?? 0).DefaultIfEmpty(0).Max();
                found.Add((bn, most));
            }
            foreach (var (bn, n) in found.OrderByDescending(f => f.Item2).Take(30)) Console.WriteLine($"{bn} {n}");
            return 0;
        }
        foreach (var name in names)
        {
            polys.Clear(); planeIds.Clear(); planeHorizontal.Clear(); skippedDoors = skippedActions = 0;
            var sw = Stopwatch.StartNew();
            if (name.StartsWith("rmb:")) LoadInterior(blocks, arch, name.Substring(4));
            else if (!LoadDungeon(maps, blocks, arch, name)) { Console.WriteLine($"## {name}: not found"); continue; }
            double loadMs = sw.Elapsed.TotalMilliseconds;
            Analyse(name, loadMs);
        }
        return 0;
    }

    static bool LoadDungeon(MapsFile maps, BlocksFile blocks, Arch3dFile arch, string name)
    {
        DFLocation location = default; bool found = false;
        for (int r = 0; r < maps.RegionCount && !found; r++)
        {
            if (!maps.LoadRegion(r)) continue;
            var region = maps.GetRegion(r);
            if (region.MapNames == null) continue;
            for (int l = 0; l < region.LocationCount && !found; l++)
            {
                bool byId = name.StartsWith("#");
                if (!byId && !string.Equals(region.MapNames[l], name, StringComparison.OrdinalIgnoreCase)) continue;
                if (byId && region.MapTable[l].MapId.ToString() != name.Substring(1)) continue;
                var c = maps.GetLocation(r, l);
                if (c.HasDungeon) { location = c; found = true; }
            }
        }
        if (!found) return false;
        foreach (var db in location.Dungeon.Blocks)
        {
            var block = blocks.GetBlock(db.BlockName);
            var offset = new V3(db.X * BlockSide, 0, db.Z * BlockSide);
            if (block.RdbBlock.ObjectRootList == null) continue;
            foreach (var group in block.RdbBlock.ObjectRootList)
            {
                if (group.RdbObjects == null) continue;
                foreach (var obj in group.RdbObjects)
                {
                    if (obj.Type != DFBlock.RdbResourceTypes.Model) continue;
                    var reference = block.RdbBlock.ModelReferenceList[obj.Resources.ModelResource.ModelIndex];
                    uint id = reference.ModelIdNum;
                    if (id == 70300 || (id >= 42500 && id <= 42571)) continue; // exit door, tapestries: no collider
                    bool isDoor = id != 72100 && reference.Description is "DOR" or "DDR" or "NEW" or "CAV";
                    if (isDoor) { skippedDoors++; continue; } // doors are things in every design
                    // Any model with an action is treated as a runtime object here (the converter keeps some static).
                    if (obj.Resources.ModelResource.ActionResource.Flags != 0) { skippedActions++; continue; }
                    const double toRad = Math.PI / 180;
                    var m = obj.Resources.ModelResource;
                    AddModel(arch, id, new V3(obj.XPos, -obj.YPos, obj.ZPos) + offset,
                        -m.XRotation / BlocksFile.RotationDivisor * toRad, -m.YRotation / BlocksFile.RotationDivisor * toRad, -m.ZRotation / BlocksFile.RotationDivisor * toRad);
                }
            }
        }
        return true;
    }

    static void LoadInterior(BlocksFile blocks, Arch3dFile arch, string blockName)
    {
        var block = blocks.GetBlock(blockName);
        // One building, as one house is entered at a time: the sub-record with the most interior models.
        var recs = block.RmbBlock.SubRecords.Select(s => s.Interior.Block3dObjectRecords).Where(r => r != null).OrderByDescending(r => r.Length).First();
        // As DaggerfallInterior.cs:405-445: props (ObjectType 3) sit at +YPos lifted by their lowest vertex; all models
        // take X, Y and Z rotation and the record's scale. (IsBadInteriorModel only drops model 31000 in ARMRGL01
        // record 1, not one of the blocks measured here.)
        const double toRadI = Math.PI / 180;
        foreach (var o in recs)
        {
            V3 pos;
            if (o.ObjectType == 3)
            {
                int rec = arch.GetRecordIndex(o.ModelIdNum);
                if (rec < 0) continue;
                double bottom = arch.GetMesh(rec).SubMeshes.SelectMany(m => m.Planes).SelectMany(q => q.Points).Min(q => -q.Y);
                pos = new V3(o.XPos, o.YPos - bottom, o.ZPos);
            }
            else pos = new V3(o.XPos, -o.YPos, o.ZPos);
            var scale = new V3(o.XScale == 0 ? 1 : o.XScale, o.YScale == 0 ? 1 : o.YScale, o.ZScale == 0 ? 1 : o.ZScale);
            AddModel(arch, o.ModelIdNum, pos, -o.XRotation / BlocksFile.RotationDivisor * toRadI,
                -o.YRotation / BlocksFile.RotationDivisor * toRadI, -o.ZRotation / BlocksFile.RotationDivisor * toRadI, scale);
        }
    }

    static V3 Rotate(V3 p, double rx, double ry, double rz)
    {
        double c = Math.Cos(ry), s = Math.Sin(ry);
        p = new V3(p.X * c + p.Z * s, p.Y, -p.X * s + p.Z * c);
        c = Math.Cos(rx); s = Math.Sin(rx);
        p = new V3(p.X, p.Y * c - p.Z * s, p.Y * s + p.Z * c);
        c = Math.Cos(rz); s = Math.Sin(rz);
        return new V3(p.X * c - p.Y * s, p.X * s + p.Y * c, p.Z);
    }
    static V3 ToDoom(V3 u) => new(u.X * Scale, u.Z * Scale, u.Y * Scale);

    static void AddModel(Arch3dFile arch, uint id, V3 position, double rx, double ry, double rz, V3? scale = null)
    {
        int record = arch.GetRecordIndex(id);
        if (record < 0) return;
        var mesh = arch.GetMesh(record);
        foreach (var sub in mesh.SubMeshes)
            foreach (var plane in sub.Planes)
            {
                if (plane.Points.Length < 3) continue;
                var sc = scale ?? new V3(1, 1, 1);
                var pts = plane.Points.Select(p => ToDoom(Rotate(new V3(p.X * sc.X, -p.Y * sc.Y, p.Z * sc.Z), rx, ry, rz) + position)).ToArray();
                var f = plane.Points[0];
                var stored = ToDoom(Rotate(new V3(f.NX, -f.NY, f.NZ), rx, ry, rz));
                // Newell normal from the points, oriented like the stored normal.
                double nx = 0, ny = 0, nz = 0;
                for (int i = 0; i < pts.Length; i++)
                {
                    var a = pts[i]; var b = pts[(i + 1) % pts.Length];
                    nx += (a.Y - b.Y) * (a.Z + b.Z); ny += (a.Z - b.Z) * (a.X + b.X); nz += (a.X - b.X) * (a.Y + b.Y);
                }
                double len = Math.Sqrt(nx * nx + ny * ny + nz * nz);
                if (len < 1e-6) continue;
                var n = new V3(nx / len, ny / len, nz / len);
                if (n.Dot(stored) < 0) n = new V3(-n.X, -n.Y, -n.Z);
                var poly = new Poly { P = pts, N = n, D = n.Dot(pts[0]), Area = len / 2, Model = id };
                poly.Planarity = pts.Max(p => Math.Abs(n.Dot(p) - poly.D));
                poly.MinX = pts.Min(p => p.X); poly.MaxX = pts.Max(p => p.X); poly.MinY = pts.Min(p => p.Y); poly.MaxY = pts.Max(p => p.Y);
                var key = ((long)Math.Round(n.X * 500), (long)Math.Round(n.Y * 500), (long)Math.Round(n.Z * 500), (long)Math.Round(poly.D * 2));
                if (!planeIds.TryGetValue(key, out int pid)) { pid = planeIds.Count; planeIds[key] = pid; planeHorizontal.Add(Math.Abs(n.Z) > 0.9995); }
                poly.PlaneId = pid;
                polys.Add(poly);
            }
    }

    // --- Column queries ---------------------------------------------------------------------------
    const double Bucket = 64;
    static Dictionary<(int, int), List<Poly>> grid;
    static List<(double z, bool up, int plane)> hits = new();

    record struct Interval(double Lo, double Hi, int FloorPlane, int CeilPlane);

    // The free intervals on the vertical line at (x, y): each runs from an up-facing face to the next down-facing face.
    static List<Interval> Column(double x, double y, out bool messy)
    {
        hits.Clear(); messy = false;
        if (grid.TryGetValue(((int)Math.Floor(x / Bucket), (int)Math.Floor(y / Bucket)), out var list))
            foreach (var p in list)
                if (x >= p.MinX && x <= p.MaxX && y >= p.MinY && y <= p.MaxY && p.Contains(x, y))
                    hits.Add((p.ZAt(x, y), p.N.Z > 0, p.PlaneId));
        hits.Sort((a, b) => a.z.CompareTo(b.z));
        var result = new List<Interval>();
        int lastUp = -1; double lastUpZ = 0;
        bool prevUp = false, any = false; double prevZ = 0;
        foreach (var h in hits)
        {
            // Two floors or two ceilings in a row, apart: overlapping or open-backed models, so the order is ambiguous.
            if (any && h.up == prevUp && h.z - prevZ > 0.5) messy = true;
            prevZ = h.z;
            if (h.up) { lastUp = h.plane; lastUpZ = h.z; }
            else if (lastUp >= 0) { result.Add(new Interval(lastUpZ, h.z, lastUp, h.plane)); lastUp = -1; }
            prevUp = h.up; any = true;
        }
        return result;
    }

    static List<Interval> Walkable(List<Interval> all) => all.Where(i => i.Hi - i.Lo >= Crouch).ToList();
    static string Signature(List<Interval> w) => string.Join(";", w.Select(i => i.FloorPlane + "/" + i.CeilPlane));

    // Like today's converter's "real wall to nearest boundary" (AngledCollision.MeasureFit): every 4 units along each
    // vertical face at least 16 tall, the distance to the nearest exact line, capped at 24. Only faces with walkable
    // space in front of them count (the converter instead requires a line whose spans overlap the wall's heights).
    static void WallFit(List<(double x0, double y0, double x1, double y1)> lines)
    {
        const double B = 32, Cap = 24;
        var index = new Dictionary<(int, int), List<int>>();
        for (int n = 0; n < lines.Count; n++)
        {
            var l = lines[n];
            for (int i = (int)Math.Floor((Math.Min(l.x0, l.x1) - Cap) / B); i <= (int)Math.Floor((Math.Max(l.x0, l.x1) + Cap) / B); i++)
                for (int j = (int)Math.Floor((Math.Min(l.y0, l.y1) - Cap) / B); j <= (int)Math.Floor((Math.Max(l.y0, l.y1) + Cap) / B); j++)
                {
                    if (!index.TryGetValue((i, j), out var c)) index[(i, j)] = c = new();
                    c.Add(n);
                }
        }
        static double Seg(double x, double y, double x0, double y0, double x1, double y1)
        {
            double dx = x1 - x0, dy = y1 - y0, t = ((x - x0) * dx + (y - y0) * dy) / Math.Max(1e-9, dx * dx + dy * dy);
            t = Math.Clamp(t, 0, 1); double ex = x0 + t * dx - x, ey = y0 + t * dy - y;
            return Math.Sqrt(ex * ex + ey * ey);
        }
        var d = new List<double>();
        foreach (var p in polys.Where(p => p.Vertical))
        {
            double zLo = p.P.Min(q => q.Z), zHi = p.P.Max(q => q.Z);
            if (zHi - zLo < 16) continue;
            double hx = -p.N.Y, hy = p.N.X, hl = Math.Sqrt(hx * hx + hy * hy); hx /= hl; hy /= hl;
            var a = p.P.MinBy(q => q.X * hx + q.Y * hy); var b = p.P.MaxBy(q => q.X * hx + q.Y * hy);
            double len = (b.X - a.X) * hx + (b.Y - a.Y) * hy;
            int samples = Math.Max(1, (int)(len / 4));
            for (int k = 0; k < samples; k++)
            {
                double r = (k + 0.5) / samples, x = a.X + r * (b.X - a.X), y = a.Y + r * (b.Y - a.Y);
                var front = Walkable(Column(x + p.N.X * 2, y + p.N.Y * 2, out _));
                if (!front.Any(v => Math.Min(v.Hi, zHi) - Math.Max(v.Lo, zLo) > 0)) continue;
                double best = Cap;
                if (index.TryGetValue(((int)Math.Floor(x / B), (int)Math.Floor(y / B)), out var list))
                    foreach (int n in list) best = Math.Min(best, Seg(x, y, lines[n].x0, lines[n].y0, lines[n].x1, lines[n].y1));
                d.Add(best);
            }
        }
        if (d.Count == 0) return;
        d.Sort();
        Console.WriteLine(FormattableString.Invariant($"real wall to nearest exact line (cap 24): samples {d.Count}, mean {d.Average():F2}, median {d[d.Count / 2]:F2}, p95 {d[(int)(d.Count * 0.95)]:F2}, within 1 unit {100.0 * d.Count(v => v <= 1) / d.Count:F1}%, within 3 units {100.0 * d.Count(v => v <= 3) / d.Count:F1}%"));
    }

    // Splits the exact boundary segments where they cross or touch, as a map builder must, and counts the planar graph.
    static void Arrangement(List<(double x0, double y0, double x1, double y1)> segs)
    {
        var sw = Stopwatch.StartNew();
        const double Snap = 0.5, B = 128;
        var buckets = new Dictionary<(int, int), List<int>>();
        for (int s = 0; s < segs.Count; s++)
        {
            var g = segs[s];
            for (int i = (int)Math.Floor(Math.Min(g.x0, g.x1) / B); i <= (int)Math.Floor(Math.Max(g.x0, g.x1) / B); i++)
                for (int j = (int)Math.Floor(Math.Min(g.y0, g.y1) / B); j <= (int)Math.Floor(Math.Max(g.y0, g.y1) / B); j++)
                {
                    if (!buckets.TryGetValue((i, j), out var l)) buckets[(i, j)] = l = new();
                    l.Add(s);
                }
        }
        var cuts = segs.Select(_ => new List<double> { 0, 1 }).ToArray();
        var pairs = new HashSet<long>();
        int crossings = 0, tees = 0;
        foreach (var l in buckets.Values)
            for (int a = 0; a < l.Count; a++)
                for (int b = a + 1; b < l.Count; b++)
                {
                    int s = Math.Min(l[a], l[b]), t = Math.Max(l[a], l[b]);
                    if (!pairs.Add((long)s * segs.Count + t)) continue;
                    var p = segs[s]; var q = segs[t];
                    double rx = p.x1 - p.x0, ry = p.y1 - p.y0, sx = q.x1 - q.x0, sy = q.y1 - q.y0;
                    double den = rx * sy - ry * sx, lp = Math.Sqrt(rx * rx + ry * ry), lq = Math.Sqrt(sx * sx + sy * sy);
                    if (Math.Abs(den) < 1e-9 * lp * lq) continue; // parallel (collinear pieces were merged already)
                    double u = ((q.x0 - p.x0) * sy - (q.y0 - p.y0) * sx) / den, v = ((q.x0 - p.x0) * ry - (q.y0 - p.y0) * rx) / den;
                    double eu = Snap / lp, ev = Snap / lq;
                    if (u < -eu || u > 1 + eu || v < -ev || v > 1 + ev) continue;
                    bool innerU = u > eu && u < 1 - eu, innerV = v > ev && v < 1 - ev;
                    if (innerU) cuts[s].Add(u);
                    if (innerV) cuts[t].Add(v);
                    if (innerU && innerV) crossings++; else if (innerU || innerV) tees++;
                }
        var vid = new Dictionary<(long, long), int>();
        int V((double x, double y) pt) { var k = ((long)Math.Round(pt.x / Snap), (long)Math.Round(pt.y / Snap)); if (!vid.TryGetValue(k, out int id)) vid[k] = id = vid.Count; return id; }
        var edges = new HashSet<(int, int)>();
        int shortEdges = 0;
        for (int s = 0; s < segs.Count; s++)
        {
            var g = segs[s]; var c = cuts[s]; c.Sort();
            for (int k = 0; k + 1 < c.Count; k++)
            {
                var a = (g.x0 + (g.x1 - g.x0) * c[k], g.y0 + (g.y1 - g.y0) * c[k]);
                var b = (g.x0 + (g.x1 - g.x0) * c[k + 1], g.y0 + (g.y1 - g.y0) * c[k + 1]);
                int va = V(a), vb = V(b);
                if (va == vb) continue;
                if (edges.Add((Math.Min(va, vb), Math.Max(va, vb))) && Math.Sqrt((a.Item1 - b.Item1) * (a.Item1 - b.Item1) + (a.Item2 - b.Item2) * (a.Item2 - b.Item2)) < 2) shortEdges++;
            }
        }
        var parent = Enumerable.Range(0, vid.Count).ToArray();
        int Find(int x) { while (parent[x] != x) x = parent[x] = parent[parent[x]]; return x; }
        foreach (var (a, b) in edges) parent[Find(a)] = Find(b);
        int components = Enumerable.Range(0, vid.Count).Count(x => Find(x) == x);
        int faces = edges.Count - vid.Count + components + 1;
        Console.WriteLine($"arrangement: {crossings} crossings, {tees} T-junctions -> {vid.Count} vertices, {edges.Count} linedefs ({shortEdges} under 2 units), {faces} faces incl. solid and outside (Euler); {sw.Elapsed.TotalMilliseconds:F0} ms");
    }

    static void Analyse(string name, double loadMs)
    {
        var sw = Stopwatch.StartNew();
        grid = new();
        foreach (var p in polys)
        {
            if (p.Vertical) continue;
            for (int i = (int)Math.Floor(p.MinX / Bucket); i <= (int)Math.Floor(p.MaxX / Bucket); i++)
                for (int j = (int)Math.Floor(p.MinY / Bucket); j <= (int)Math.Floor(p.MaxY / Bucket); j++)
                {
                    if (!grid.TryGetValue((i, j), out var l)) grid[(i, j)] = l = new();
                    l.Add(p);
                }
        }

        // 1. Faces by orientation, by area.
        double total = polys.Sum(p => p.Area);
        double A(Func<Poly, bool> f) => polys.Where(f).Sum(p => p.Area) / total * 100;
        int nonPlanar = polys.Count(p => p.Planarity > 0.5);
        double cos70 = Math.Cos(70 * Math.PI / 180);
        Console.WriteLine($"## {name}");
        Console.WriteLine($"faces {polys.Count}, planes {planeIds.Count}, doors skipped {skippedDoors}, action models skipped {skippedActions}, non-planar (>0.5u) {nonPlanar}");
        Console.WriteLine($"face area %: flat floor {A(p => p.N.Z > 0.9995):F1}, walkable slope {A(p => p.N.Z > cos70 && p.N.Z <= 0.9995):F1}, steep up {A(p => p.N.Z > 1e-3 && p.N.Z <= cos70):F1}, vertical {A(p => p.Vertical):F1}, steep down {A(p => p.N.Z < -1e-3 && p.N.Z >= -cos70):F1}, sloped ceiling {A(p => p.N.Z < -cos70 && p.N.Z >= -0.9995):F1}, flat ceiling {A(p => p.N.Z < -0.9995):F1}");
        // Floor slopes against UZDoom's limits: STEEPSLOPE (normal z 0.70712, about 45 degrees, the default
        // MaxSlopeSteepness) and the Doomerfall player's 70 degrees (DoomerfallClimb.SteepNormalZ 0.34202).
        const double steep45 = 46342 / 65536.0;
        Console.WriteLine($"floor face area % by slope: up to 45deg {A(p => p.N.Z > steep45 && p.N.Z <= 0.9995):F2}, 45-70deg {A(p => p.N.Z > cos70 && p.N.Z <= steep45):F2}, over 70deg {A(p => p.N.Z > 1e-3 && p.N.Z <= cos70):F2}");
        // Wall directions: what a square grid can follow exactly.
        double wallLen = 0, axis = 0, diag = 0;
        foreach (var p in polys.Where(p => p.Vertical))
        {
            double ang = Math.Atan2(p.N.Y, p.N.X) * 180 / Math.PI, w = p.Area;
            double m90 = Math.Abs(ang - 90 * Math.Round(ang / 90)), m45 = Math.Abs(ang - 45 * Math.Round(ang / 45));
            wallLen += w; if (m90 < 0.5) axis += w; else if (m45 < 0.5) diag += w;
        }
        Console.WriteLine($"vertical face area by direction %: axis {axis / wallLen * 100:F1}, 45deg {diag / wallLen * 100:F1}, other {(wallLen - axis - diag) / wallLen * 100:F1}");

        double tSetup = sw.Elapsed.TotalMilliseconds;
        // 2. Columns on a fine sample grid.
        double minX = polys.Min(p => p.MinX), maxX = polys.Max(p => p.MaxX), minY = polys.Min(p => p.MinY), maxY = polys.Max(p => p.MaxY);
        int w0 = (int)Math.Ceiling((maxX - minX) / SampleStep), h0 = (int)Math.Ceiling((maxY - minY) / SampleStep);
        var sig = new int[w0 * h0]; var sigIds = new Dictionary<string, int> { [""] = 0 };
        long open = 0, plain = 0, sloped = 0, stacked = 0, stackedSloped = 0, messy = 0, slopedFloor = 0, slopedCeil = 0, hidden = 0;
        for (int j = 0; j < h0; j++)
            for (int i = 0; i < w0; i++)
            {
                double x = minX + (i + 0.5) * SampleStep, y = minY + (j + 0.5) * SampleStep;
                var all = Column(x, y, out bool m);
                var walk = Walkable(all);
                if (walk.Count == 0) continue;
                open++;
                if (m) messy++;
                if (all.Count > walk.Count) hidden++; // thin gaps too low to stand in, still part of the exact shape
                bool anySlope = walk.Any(v => !planeHorizontal[v.FloorPlane] || !planeHorizontal[v.CeilPlane]);
                if (walk.Any(v => !planeHorizontal[v.FloorPlane])) slopedFloor++;
                if (walk.Any(v => !planeHorizontal[v.CeilPlane])) slopedCeil++;
                if (walk.Count == 1) { if (anySlope) sloped++; else plain++; }
                else { stacked++; if (anySlope) stackedSloped++; }
                string s = Signature(walk);
                if (!sigIds.TryGetValue(s, out int sid)) { sid = sigIds.Count; sigIds[s] = sid; }
                sig[i + j * w0] = sid;
            }
        double pct(long v) => open == 0 ? 0 : v * 100.0 / open;
        double cellArea = SampleStep * SampleStep;
        Console.WriteLine($"open floor area {open * cellArea / 1e6:F2} M sq units ({open} samples at {SampleStep})");
        Console.WriteLine($"open area %: one interval flat {pct(plain):F1}, one interval sloped {pct(sloped):F1}, stacked (3D floor) {pct(stacked):F1} (of which sloped {pct(stackedSloped):F1}); sloped floor {pct(slopedFloor):F1}, sloped ceiling {pct(slopedCeil):F1}; extra too-low gaps {pct(hidden):F1}; messy order {pct(messy):F1}");

        // 3. Regions: 4-connected samples with the same walkable signature (each is one exact sector, or a 3D floor stack).
        var label = new int[sig.Length]; int regions = 0, tiny = 0, small = 0; long tinyArea = 0;
        var stack = new Stack<int>();
        for (int k = 0; k < sig.Length; k++)
        {
            if (sig[k] == 0 || label[k] != 0) continue;
            regions++; int size = 0; stack.Push(k); label[k] = regions;
            while (stack.Count > 0)
            {
                int c = stack.Pop(); size++;
                int ci = c % w0, cj = c / w0;
                void Try(int ni, int nj) { if (ni < 0 || nj < 0 || ni >= w0 || nj >= h0) return; int n = ni + nj * w0; if (label[n] == 0 && sig[n] == sig[c]) { label[n] = regions; stack.Push(n); } }
                Try(ci + 1, cj); Try(ci - 1, cj); Try(ci, cj + 1); Try(ci, cj - 1);
            }
            if (size * cellArea < 64) { tiny++; tinyArea += size; }
            else if (size * cellArea < 256) small++;
        }
        Console.WriteLine($"regions (exact sectors, sampled): {regions}, of them under 64 sq u: {tiny} ({tinyArea * 100.0 / Math.Max(1, open):F2}% of area), 64-256 sq u: {small}");

        double tSampled = sw.Elapsed.TotalMilliseconds;
        // 4. Exact lines: projected source edges where the walkable signature differs on the two sides, merged when collinear.
        var segs = new Dictionary<(long, long), List<(double, double)>>();
        // Each merged line keeps the true direction and offset of its first segment; others are projected onto it.
        var refs = new Dictionary<(long, long), (double ux, double uy, double off)>();
        int tested = 0;
        var seen = new HashSet<(long, long, long, long)>();
        foreach (var p in polys)
        {
            for (int e = 0; e < p.P.Length; e++)
            {
                var a = p.P[e]; var b = p.P[(e + 1) % p.P.Length];
                double dx = b.X - a.X, dy = b.Y - a.Y, l = Math.Sqrt(dx * dx + dy * dy);
                if (l < 1) continue;
                var k = (Math.Round(Math.Min(a.X, b.X) * 2) == Math.Round(a.X * 2) && (a.X != b.X || a.Y < b.Y)) ? ((long)Math.Round(a.X * 2), (long)Math.Round(a.Y * 2), (long)Math.Round(b.X * 2), (long)Math.Round(b.Y * 2)) : ((long)Math.Round(b.X * 2), (long)Math.Round(b.Y * 2), (long)Math.Round(a.X * 2), (long)Math.Round(a.Y * 2));
                if (!seen.Add(k)) continue;
                tested++;
                double mx = (a.X + b.X) / 2, my = (a.Y + b.Y) / 2, ox = -dy / l * 2, oy = dx / l * 2;
                string s1 = Signature(Walkable(Column(mx + ox, my + oy, out _))), s2 = Signature(Walkable(Column(mx - ox, my - oy, out _)));
                if (s1 == s2) continue;
                // Line key: direction folded to [0,180), offset from origin.
                double ang = Math.Atan2(dy, dx); if (ang < 0) ang += Math.PI; if (ang >= Math.PI - 1e-9) ang -= Math.PI;
                double ux = Math.Cos(ang), uy = Math.Sin(ang), off = -uy * a.X + ux * a.Y;
                var lk = ((long)Math.Round(ang * 180 / Math.PI * 10), (long)Math.Round(off * 2));
                if (!refs.TryGetValue(lk, out var rf)) refs[lk] = rf = (ux, uy, off);
                double t0 = rf.ux * a.X + rf.uy * a.Y, t1 = rf.ux * b.X + rf.uy * b.Y;
                if (!segs.TryGetValue(lk, out var lst)) segs[lk] = lst = new();
                lst.Add((Math.Min(t0, t1), Math.Max(t0, t1)));
            }
        }
        // Vertical faces standing in open space (capless pillars, railings, partitions): the floor and ceiling run on
        // under them, so they are not signature boundaries, but they still block the body and must become lines.
        int innerWalls = 0, partialWalls = 0; double innerLen = 0, partialLen = 0;
        foreach (var p in polys.Where(p => p.Vertical))
        {
            double hx = -p.N.Y, hy = p.N.X, hl = Math.Sqrt(hx * hx + hy * hy); hx /= hl; hy /= hl;
            var a = p.P.MinBy(q => q.X * hx + q.Y * hy); var b = p.P.MaxBy(q => q.X * hx + q.Y * hy);
            double l = (b.X - a.X) * hx + (b.Y - a.Y) * hy;
            if (l < 1) continue;
            double zLo = p.P.Min(q => q.Z), zHi = p.P.Max(q => q.Z), mx = (a.X + b.X) / 2, my = (a.Y + b.Y) / 2;
            var w1 = Walkable(Column(mx + p.N.X * 2, my + p.N.Y * 2, out _));
            var w2 = Walkable(Column(mx - p.N.X * 2, my - p.N.Y * 2, out _));
            if (w1.Count == 0 || Signature(w1) != Signature(w2)) continue;
            if (!w1.Any(v => Math.Min(v.Hi, zHi) - Math.Max(v.Lo + Step, zLo) > 0)) continue; // steppable or out of reach
            innerWalls++; innerLen += l;
            // Full height: from step height or lower up to the ceiling of an interval it blocks. Otherwise air is left above
            // (a railing or low partition), which a plain blocking line cannot hold.
            if (!w1.Any(v => zLo <= v.Lo + Step && zHi >= v.Hi - 2)) { partialWalls++; partialLen += l; }
            double ang = Math.Atan2(hy, hx); if (ang < 0) ang += Math.PI; if (ang >= Math.PI - 1e-9) ang -= Math.PI;
            double ux = Math.Cos(ang), uy = Math.Sin(ang), off = -uy * a.X + ux * a.Y;
            var lk = ((long)Math.Round(ang * 180 / Math.PI * 10), (long)Math.Round(off * 2));
            if (!refs.TryGetValue(lk, out var rf)) refs[lk] = rf = (ux, uy, off);
                double t0 = rf.ux * a.X + rf.uy * a.Y, t1 = rf.ux * b.X + rf.uy * b.Y;
            if (!segs.TryGetValue(lk, out var lst)) segs[lk] = lst = new();
            lst.Add((Math.Min(t0, t1), Math.Max(t0, t1)));
        }
        Console.WriteLine($"vertical faces inside open space that block the body: {innerWalls}, length {innerLen / 1000:F1}k, of which partial height (air above) {partialWalls}, length {partialLen / 1000:F1}k (all added to the lines below)");
        int lines = 0, axisLines = 0; double lineLen = 0, axisLen = 0;
        var merged = new List<(double x0, double y0, double x1, double y1)>();
        foreach (var (k, lst) in segs)
        {
            lst.Sort();
            double s = lst[0].Item1, e = lst[0].Item2;
            var rk = refs[k]; double offK = rk.off, uxK = rk.ux, uyK = rk.uy;
            void Emit()
            {
                lines++; lineLen += e - s; long ang = k.Item1 % 900; if (ang == 0) { axisLines++; axisLen += e - s; }
                merged.Add((uxK * s - uyK * offK, uyK * s + uxK * offK, uxK * e - uyK * offK, uyK * e + uxK * offK));
            }
            foreach (var (a, b) in lst.Skip(1)) { if (a <= e + 0.5) e = Math.Max(e, b); else { Emit(); s = a; e = b; } }
            Emit();
        }
        Console.WriteLine($"exact boundary lines (merged collinear, before intersection splits): {lines}, axis-aligned {axisLines * 100.0 / Math.Max(1, lines):F1}% of lines and {axisLen * 100 / Math.Max(1, lineLen):F1}% of length, total length {lineLen / 1000:F1}k; edges tested {tested}");
        double tLines = sw.Elapsed.TotalMilliseconds;
        Arrangement(merged);
        double tEnd = sw.Elapsed.TotalMilliseconds;
        WallFit(merged); // measuring only, timed outside the stages below
        Console.WriteLine($"time: load {loadMs:F0} ms, analysis {tEnd:F0} ms = face stats and buckets {tSetup:F0}, 4-unit sampling and regions (measuring only) {tSampled - tSetup:F0}, candidate lines with side tests {tLines - tSampled:F0}, splitting {tEnd - tLines:F0}");
        Console.WriteLine();
    }
}
