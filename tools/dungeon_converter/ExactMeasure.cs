// Scores any converted dungeon map (today's grid or --exact-shape) against the real model faces (--exact-measure <wad>).
// Measuring only; see work/notes/20261202-225844.md. Same models, same sample points, for both maps.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

static partial class Program
{
    static string exactMeasure;

    sealed class MSector { public double Fz, Fa, Fb, Fd, Fc, Cz, Ca, Cb, Cd, Cc; public bool FPlane, CPlane; public int Id; public List<int> Tags = new();
        public double F(double x, double y) => FPlane ? -(Fa * x + Fb * y + Fd) / Fc : Fz;
        public double C(double x, double y) => CPlane ? -(Ca * x + Cb * y + Cd) / Cc : Cz; }
    sealed class MLine { public double X0, Y0, X1, Y1; public int Front = -1, Back = -1; public bool Block; }

    static int RunExactMeasure(string wad, V3 start)
    {
        XLoadFaces();
        if (wad.StartsWith("column:")) // diagnostic: the model's air layers at x,y
        {
            var at = wad.Substring(7).Split(',').Select(v => double.Parse(v, CultureInfo.InvariantCulture)).ToArray();
            foreach (var v in XColumn(at[0], at[1])) Console.WriteLine(FormattableString.Invariant($"air {v.Lo:F1} .. {v.Hi:F1} (height {v.Hi - v.Lo:F1}){(v.Hi - v.Lo < XCrouch ? " too low" : "")}"));
            return 0;
        }
        if (wad.StartsWith("columns:")) // the same at many points, "x,y;x,y;...": one line per point, "COL x y lo-hi lo-hi ..."
        {
            string pts = wad.Substring(8);
            if (pts.StartsWith("@")) pts = File.ReadAllText(pts.Substring(1)).Replace("\r", "").Replace('\n', ';'); // "columns:@file", one x,y per line
            foreach (var p in pts.Split(';', StringSplitOptions.RemoveEmptyEntries))
            {
                var at = p.Split(',').Select(v => double.Parse(v, CultureInfo.InvariantCulture)).ToArray();
                Console.WriteLine(FormattableString.Invariant($"COL {at[0]} {at[1]}") + string.Concat(XColumn(at[0], at[1]).Select(v => FormattableString.Invariant($" {v.Lo:F1}:{v.Hi:F1}"))));
            }
            return 0;
        }
        if (wad.StartsWith("tris:")) // diagnostic: model triangles near x,y with any part between z0 and z1, within r in plan
        {
            var q = wad.Substring(5).Split(',').Select(v => double.Parse(v, CultureInfo.InvariantCulture)).ToArray();
            foreach (var t in tris)
            {
                var ps = new[] { t.A, t.B, t.C };
                if (ps.Max(p => p.Z) < q[2] || ps.Min(p => p.Z) > q[3]) continue;
                if (ps.Min(p => p.X) > q[0] + q[4] || ps.Max(p => p.X) < q[0] - q[4] || ps.Min(p => p.Y) > q[1] + q[4] || ps.Max(p => p.Y) < q[1] - q[4]) continue;
                var n = Cross(Sub(t.B, t.A), Sub(t.C, t.A)); double l = Math.Sqrt(Dot(n, n));
                Console.WriteLine(FormattableString.Invariant($"model {t.Model} inst {t.Instance} n {n.X / l:F3},{n.Y / l:F3},{n.Z / l:F3} pts {string.Join(" ", ps.Select(p => $"({p.X:F1},{p.Y:F1},{p.Z:F1})"))}"));
            }
            return 0;
        }
        if (wad == "models") // diagnostic: every model instance, its id, centre, size and how many faces are near-vertical
        {
            foreach (var g in tris.GroupBy(t => t.Instance))
            {
                var p = g.SelectMany(t => new[] { t.A, t.B, t.C }).ToList();
                int steep = g.Count(t => { var n = Cross(Sub(t.B, t.A), Sub(t.C, t.A)); double l = Math.Sqrt(Dot(n, n)); return l > 1e-9 && Math.Abs(n.Z / l) is >= 1e-3 and < 0.3; });
                Console.WriteLine(FormattableString.Invariant($"model {g.First().Model} inst {g.Key} centre {(p.Min(v => v.X) + p.Max(v => v.X)) / 2:F0},{(p.Min(v => v.Y) + p.Max(v => v.Y)) / 2:F0} size {p.Max(v => v.X) - p.Min(v => v.X):F0}x{p.Max(v => v.Y) - p.Min(v => v.Y):F0}x{p.Max(v => v.Z) - p.Min(v => v.Z):F0} z {p.Min(v => v.Z):F0} tris {g.Count()} near-vertical {steep}"));
            }
            return 0;
        }
        string text = ReadTextmap(wad);
        var vx = new List<(double x, double y)>(); var sides = new List<int>(); var secs = new List<MSector>(); var rawLines = new List<Dictionary<string, string>>();
        foreach (Match m in Regex.Matches(text, @"(vertex|linedef|sidedef|sector)\s*\{([^}]*)\}"))
        {
            var kv = new Dictionary<string, string>();
            foreach (Match p in Regex.Matches(m.Groups[2].Value, @"(\w+)\s*=\s*(""[^""]*""|[^;]+);")) kv[p.Groups[1].Value] = p.Groups[2].Value.Trim();
            double D(string k, double def = 0) => kv.TryGetValue(k, out var s) ? double.Parse(s, CultureInfo.InvariantCulture) : def;
            switch (m.Groups[1].Value)
            {
                case "vertex": vx.Add((D("x"), D("y"))); break;
                case "sidedef": sides.Add((int)D("sector")); break;
                case "linedef": rawLines.Add(kv); break;
                case "sector":
                    secs.Add(new MSector
                    {
                        Fz = D("heightfloor"), Cz = D("heightceiling"), Id = (int)D("id"),
                        FPlane = kv.ContainsKey("floorplane_c"), Fa = D("floorplane_a"), Fb = D("floorplane_b"), Fc = D("floorplane_c", 1), Fd = D("floorplane_d"),
                        CPlane = kv.ContainsKey("ceilingplane_c"), Ca = D("ceilingplane_a"), Cb = D("ceilingplane_b"), Cc = D("ceilingplane_c", 1), Cd = D("ceilingplane_d"),
                    });
                    if (secs[^1].Id > 0) secs[^1].Tags.Add(secs[^1].Id);
                    if (kv.TryGetValue("moreids", out var more)) secs[^1].Tags.AddRange(more.Trim('"').Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse));
                    break;
            }
        }
        var control = new HashSet<int>();
        var slabs = new Dictionary<int, List<int>>(); // sector tag -> solid 3D-floor control sectors
        var lines = new List<MLine>();
        foreach (var kv in rawLines)
        {
            int I(string k, int def = -1) => kv.TryGetValue(k, out var s) ? int.Parse(s) : def;
            var l = new MLine { X0 = vx[I("v1")].x, Y0 = vx[I("v1")].y, X1 = vx[I("v2")].x, Y1 = vx[I("v2")].y, Block = kv.ContainsKey("blocking") };
            l.Front = I("sidefront") >= 0 ? sides[I("sidefront")] : -1; l.Back = I("sideback") >= 0 ? sides[I("sideback")] : -1;
            if (I("special", 0) == 160)
            {
                control.Add(l.Front);
                if ((I("arg1", 0) & 3) == 1) { if (!slabs.TryGetValue(I("arg0"), out var s)) slabs[I("arg0")] = s = new(); s.Add(l.Front); }
            }
            lines.Add(l);
        }
        lines.RemoveAll(l => control.Contains(l.Front));
        int ctrlCount = control.Count;
        Console.WriteLine($"map: sectors {secs.Count - ctrlCount} + {ctrlCount} control, linedefs {rawLines.Count} ({lines.Count} outside control sectors), vertices {vx.Count}");

        // Point location: nearest line crossed by a ray towards +x.
        const double Row = 16;
        var rows = new Dictionary<int, List<MLine>>();
        foreach (var l in lines)
            for (int r = (int)Math.Floor(Math.Min(l.Y0, l.Y1) / Row); r <= (int)Math.Floor(Math.Max(l.Y0, l.Y1) / Row); r++)
            {
                if (!rows.TryGetValue(r, out var list)) rows[r] = list = new();
                list.Add(l);
            }
        int SectorAt(double x, double y)
        {
            if (!rows.TryGetValue((int)Math.Floor(y / Row), out var list)) return -1;
            double best = double.MaxValue; MLine hit = null;
            foreach (var l in list)
            {
                if ((l.Y0 > y) == (l.Y1 > y)) continue;
                double xi = l.X0 + (y - l.Y0) / (l.Y1 - l.Y0) * (l.X1 - l.X0);
                if (xi > x && xi < best) { best = xi; hit = l; }
            }
            if (hit == null) return -1;
            bool right = (hit.X1 - hit.X0) * (y - hit.Y0) - (hit.Y1 - hit.Y0) * (x - hit.X0) < 0;
            return right ? hit.Front : hit.Back;
        }
        List<(double lo, double hi)> MapAir(int s, double x, double y)
        {
            var air = new List<(double lo, double hi)>();
            if (s < 0) return air;
            var sec = secs[s];
            air.Add((sec.F(x, y), sec.C(x, y)));
            foreach (int tag in sec.Tags)
                if (slabs.TryGetValue(tag, out var cs))
                foreach (int c in cs)
                {
                    double lo = secs[c].F(x, y), hi = secs[c].C(x, y);
                    var next = new List<(double, double)>();
                    foreach (var (a, b) in air) { if (lo > a) next.Add((a, Math.Min(b, lo))); if (hi < b) next.Add((Math.Max(a, hi), b)); }
                    air = next;
                }
            air.RemoveAll(a => a.hi - a.lo < XCrouch);
            return air;
        }

        // 1. Floor and ceiling height against the model, every 8 units (offset so no sample sits on a 12-unit grid line).
        double minX = xFaces.Min(f => f.MinX), maxX = xFaces.Max(f => f.MaxX), minY = xFaces.Min(f => f.MinY), maxY = xFaces.Max(f => f.MaxY);
        var fe = new List<double>(); var ce = new List<double>(); int modelAir = 0, missing = 0, extra = 0, samples = 0;
        for (double y = minY + 5.11; y < maxY; y += 8)
            for (double x = minX + 2.37; x < maxX; x += 8)
            {
                var model = XWalkable(XColumn(x, y));
                var map = MapAir(SectorAt(x, y), x, y);
                if (model.Count == 0 && map.Count == 0) continue;
                samples++;
                foreach (var m in model)
                {
                    modelAir++;
                    double bestO = 0; (double lo, double hi) bestK = default;
                    foreach (var k in map) { double o = Math.Min(m.Hi, k.hi) - Math.Max(m.Lo, k.lo); if (o > bestO) { bestO = o; bestK = k; } }
                    if (bestO <= 0) { missing++; continue; }
                    fe.Add(Math.Abs(m.Lo - bestK.lo)); ce.Add(Math.Abs(m.Hi - bestK.hi));
                }
                foreach (var k in map) if (!model.Any(m => Math.Min(m.Hi, k.hi) - Math.Max(m.Lo, k.lo) > 0)) extra++;
            }
        string Stats(List<double> d) { if (d.Count == 0) return "none"; d.Sort(); return FormattableString.Invariant($"mean {d.Average():F2}, within 1 unit {100.0 * d.Count(v => v <= 1) / d.Count:F1}%, p95 {d[(int)(d.Count * 0.95)]:F2}, max {d[^1]:F1}"); }
        Console.WriteLine($"heights: {samples} sample points, {modelAir} model air layers; missing in map {missing} ({100.0 * missing / Math.Max(1, modelAir):F1}%), extra map layers {extra}");
        Console.WriteLine($"floor height error: {Stats(fe)}");
        Console.WriteLine($"ceiling height error: {Stats(ce)}");

        // 2. Real wall to nearest map line: every 4 units along each vertical face at least 16 tall with walkable air beside it.
        static double Seg(double x, double y, double x0, double y0, double x1, double y1)
        {
            double dx = x1 - x0, dy = y1 - y0, t = Math.Clamp(((x - x0) * dx + (y - y0) * dy) / Math.Max(1e-9, dx * dx + dy * dy), 0, 1);
            double ex = x0 + t * dx - x, ey = y0 + t * dy - y; return Math.Sqrt(ex * ex + ey * ey);
        }
        const double B = 32, Cap = 24;
        Dictionary<(int, int), List<(double, double, double, double)>> Index(IEnumerable<(double, double, double, double)> segsIn)
        {
            var index = new Dictionary<(int, int), List<(double, double, double, double)>>();
            foreach (var s in segsIn)
                for (int i = (int)Math.Floor((Math.Min(s.Item1, s.Item3) - Cap) / B); i <= (int)Math.Floor((Math.Max(s.Item1, s.Item3) + Cap) / B); i++)
                    for (int j = (int)Math.Floor((Math.Min(s.Item2, s.Item4) - Cap) / B); j <= (int)Math.Floor((Math.Max(s.Item2, s.Item4) + Cap) / B); j++)
                    {
                        if (!index.TryGetValue((i, j), out var c)) index[(i, j)] = c = new();
                        c.Add(s);
                    }
            return index;
        }
        double Nearest(Dictionary<(int, int), List<(double, double, double, double)>> index, double x, double y)
        {
            double best = Cap;
            if (index.TryGetValue(((int)Math.Floor(x / B), (int)Math.Floor(y / B)), out var list))
                foreach (var s in list) best = Math.Min(best, Seg(x, y, s.Item1, s.Item2, s.Item3, s.Item4));
            return best;
        }
        var mapIndex = Index(lines.Select(l => (l.X0, l.Y0, l.X1, l.Y1)));
        var wallD = new List<double>(); var misses = new Dictionary<(int, int), (double x, double y, double z0, double z1, uint model, int n)>();
        foreach (var w in xWalls)
        {
            if (w.ZHi - w.ZLo < 16) continue;
            double dx = w.X1 - w.X0, dy = w.Y1 - w.Y0, len = Math.Sqrt(dx * dx + dy * dy), nx = -dy / len * 2, ny = dx / len * 2;
            int n = Math.Max(1, (int)(len / 4));
            for (int k = 0; k < n; k++)
            {
                double r = (k + 0.5) / n, x = w.X0 + r * dx, y = w.Y0 + r * dy;
                bool beside = new[] { 1, -1 }.Any(sgn => XWalkable(XColumn(x + sgn * nx, y + sgn * ny)).Any(v => Math.Min(v.Hi, w.ZHi) - Math.Max(v.Lo, w.ZLo) > 0));
                if (!beside) continue;
                double near = Nearest(mapIndex, x, y);
                wallD.Add(near);
                if (near > 2) // missing wall: listed in 64-unit squares
                {
                    var key = ((int)Math.Floor(x / 64), (int)Math.Floor(y / 64));
                    misses[key] = misses.TryGetValue(key, out var m) ? (m.x, m.y, m.z0, m.z1, m.model, m.n + 1) : (x, y, w.ZLo, w.ZHi, w.Model, 1);
                }
            }
        }
        Console.WriteLine($"real wall to nearest map line (cap 24): samples {wallD.Count}, {Stats(wallD)}");
        Console.WriteLine($"wall samples over 2 units from any map line, in {misses.Count} 64-unit squares:");
        foreach (var m in misses.Values.OrderByDescending(m => m.n).Take(40))
            Console.WriteLine(FormattableString.Invariant($"  miss at {m.x:F0},{m.y:F0} z {m.z0:F0}..{m.z1:F0} model {m.model} samples {m.n}"));

        // 3. Map line to nearest model edge (wall footprints and outline edges of other faces), every 4 units. "Wall-like"
        // lines are one-sided, blocking, or have a floor step over the step height or too little shared air.
        var modelIndex = Index(xWalls.Select(w => (w.X0, w.Y0, w.X1, w.Y1)).Concat(xEdges));
        var lineD = new List<double>(); var wallLineD = new List<double>();
        foreach (var l in lines)
        {
            double dx = l.X1 - l.X0, dy = l.Y1 - l.Y0, len = Math.Sqrt(dx * dx + dy * dy);
            int n = Math.Max(1, (int)(len / 4));
            for (int k = 0; k < n; k++)
            {
                double r = (k + 0.5) / n, x = l.X0 + r * dx, y = l.Y0 + r * dy, d = Nearest(modelIndex, x, y);
                lineD.Add(d);
                bool wallLike = l.Back < 0 || l.Block;
                if (!wallLike)
                {
                    var a = secs[l.Front]; var b = secs[l.Back];
                    wallLike = Math.Abs(a.F(x, y) - b.F(x, y)) > XStep || Math.Min(a.C(x, y), b.C(x, y)) - Math.Max(a.F(x, y), b.F(x, y)) < XCrouch;
                }
                if (wallLike) wallLineD.Add(d);
            }
        }
        Console.WriteLine($"map line to nearest model edge (cap 24): samples {lineD.Count}, {Stats(lineD)}");
        Console.WriteLine($"wall-like map line to nearest model edge (cap 24): samples {wallLineD.Count}, {Stats(wallLineD)}");
        // Spot for frame time and screenshots: the walkable sample farthest from any wall (centre of the biggest room).
        // Distance to the nearest wall face overlapping the air's heights, or to the edge of the walkable area (sampled
        // every 16 units along 16 directions), whichever is nearer.
        double bestR = -1, bx = 0, by = 0, bz = 0;
        for (double y = minY + 5.11; y < maxY; y += 32)
            for (double x = minX + 2.37; x < maxX; x += 32)
            {
                var col = XWalkable(XColumn(x, y));
                if (col.Count != 1 || col[0].Hi - col[0].Lo < 56) continue;
                double r = 1e9, lo = col[0].Lo, hi = col[0].Hi;
                foreach (var w in xWalls)
                    if (w.ZHi > lo + 4 && w.ZLo < hi - 4) r = Math.Min(r, Seg(x, y, w.X0, w.Y0, w.X1, w.Y1));
                if (r <= bestR) continue;
                for (int k = 0; k < 16 && r > bestR; k++)
                    for (double d = 16; d < r; d += 16)
                    {
                        double sx = x + d * Math.Cos(k * Math.PI / 8), sy = y + d * Math.Sin(k * Math.PI / 8);
                        var c = XWalkable(XColumn(sx, sy));
                        if (!c.Any(v => Math.Abs(v.Lo - lo) < 40)) { r = d; break; }
                    }
                if (r > bestR && r < 1e9) { bestR = r; bx = x; by = y; bz = lo; }
            }
        Console.WriteLine(FormattableString.Invariant($"biggest room spot: {bx:F0} {by:F0} {bz:F0} (nearest wall {bestR:F0})"));
        return 0;
    }

    static string ReadTextmap(string wad)
    {
        var data = File.ReadAllBytes(wad);
        int count = BitConverter.ToInt32(data, 4), dir = BitConverter.ToInt32(data, 8);
        for (int i = 0; i < count; i++)
        {
            int pos = BitConverter.ToInt32(data, dir + i * 16), size = BitConverter.ToInt32(data, dir + i * 16 + 4);
            if (Encoding.ASCII.GetString(data, dir + i * 16 + 8, 8).TrimEnd('\0') == "TEXTMAP") return Encoding.ASCII.GetString(data, pos, size);
        }
        throw new InvalidDataException("no TEXTMAP in " + wad);
    }
}
