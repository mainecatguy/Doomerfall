// Exact-shape exteriors (--exact-exterior on a --group town conversion, beside --span-exterior): the exact converter of
// ExactShape.cs run on a town or dungeon exterior. Its faces are the town's collider triangles (buildings, roofs,
// overhangs, walls, props), the walkable terrain triangles with their own planes, and a flat sky cap; the top layer
// gets the sky ceiling. Converter tooling: the running game never passes the flag, so town output is unchanged.
// Notes: work/notes/20261203-192159.md.
//
// Single-sided tops. Exterior models close their tops (roofs, eaves, balconies, jutting floors) with up faces only;
// nothing marks the underside of an eave. The column rule reads two floors in a row as "the upper one starts the air",
// so everything under an eave would be solid down to the street. With xUnderside > 0 every up face of a model (not the
// terrain) gets a virtual down face that far below it, so the air under an eave ends just below the eave and the eave
// is a solid slab of that thickness. Inside a closed building the air between the ground and the roof's underside is
// then the hollow inside of a solid piece, which the hollow-layer pass removes as in dungeons.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;

static partial class Program
{
    static double xUnderside; // 0: off (dungeons). Thickness in map units of the slab under a model's single-sided tops.
    static readonly Dictionary<int, int> xUndersidePlane = new();
    static Func<double, double, double, bool> xParityKeep; // exteriors: parity samples only reachable layers (null: all)
    // Exteriors: the reach flood's verdict on the layer standing at (x, y, floor z): 1 reached, 0 unreached (made solid),
    // -1 in no face, -2 no layer with that floor. ExactReachCheck.cs compares it with an independent capsule flood.
    static Func<double, double, double, int> xReachState;
    static double xReachOpening; // 0: XCrouch. --exact-reach-opening <units>: a stricter flood, test control for ExactReachCheck.cs

    static void XAddFace(XFace f)
    {
        xFaces.Add(f);
        for (int i = (int)Math.Floor(f.MinX / XBucket); i <= (int)Math.Floor(f.MaxX / XBucket); i++)
            for (int j = (int)Math.Floor(f.MinY / XBucket); j <= (int)Math.Floor(f.MaxY / XBucket); j++)
            {
                if (!xBuckets.TryGetValue((i, j), out var l)) xBuckets[(i, j)] = l = new();
                l.Add(f);
            }
    }

    // The virtual down face xUnderside below an up face: same triangle in plan, its plane moved straight down.
    static XFace XUndersideOf(XFace f)
    {
        if (!xUndersidePlane.TryGetValue(f.Plane, out int pid))
        {
            var p = xPlanes[f.Plane];
            pid = xPlanes.Count;
            xPlanes.Add(new XPlane { Flat = p.Flat, Gx = p.Gx, Gy = p.Gy, H = p.H - xUnderside });
            xUndersidePlane[f.Plane] = pid;
        }
        return new XFace
        {
            Plane = pid, Up = false, Ax = f.Ax, Ay = f.Ay, Bx = f.Bx, By = f.By, Cx = f.Cx, Cy = f.Cy,
            MinX = f.MinX, MaxX = f.MaxX, MinY = f.MinY, MaxY = f.MaxY, MinZ = f.MinZ - xUnderside, MaxZ = f.MaxZ - xUnderside,
        };
    }

    // Largest opening in [lo, hi] at (x, y) left by all wall faces within reach, stacked (a house wall and the gable above
    // it are separate faces). Walls that end within a step of lo can be stepped over.
    static double XOpening(double x, double y, double lo, double hi, double reach)
    {
        var cover = new List<(double a, double b)>();
        // Every bucket within reach: a sample at 1151.9999 must still see a wall at 1152 in the next bucket.
        var seen = new HashSet<XWall>();
        for (int i = (int)Math.Floor((x - reach) / XBucket); i <= (int)Math.Floor((x + reach) / XBucket); i++)
            for (int j = (int)Math.Floor((y - reach) / XBucket); j <= (int)Math.Floor((y + reach) / XBucket); j++)
            {
                if (!xWallBuckets.TryGetValue((i, j), out var list)) continue;
                foreach (var w in list)
                {
                    if (!seen.Add(w)) continue;
                double dx = w.X1 - w.X0, dy = w.Y1 - w.Y0, l2 = dx * dx + dy * dy;
                double t = ((x - w.X0) * dx + (y - w.Y0) * dy) / l2;
                if (t < 0 || t > 1) continue;
                double ex = w.X0 + t * dx - x, ey = w.Y0 + t * dy - y;
                if (ex * ex + ey * ey > reach * reach || w.ZHi <= lo + XStep) continue;
                    cover.Add((Math.Max(lo, w.ZLo), Math.Min(hi, w.ZHi)));
                }
            }
        cover.Sort();
        double best = 0, at = lo;
        foreach (var (a, b) in cover)
        {
            if (a > at) best = Math.Max(best, a - at);
            at = Math.Max(at, b);
        }
        return Math.Max(best, hi - at);
    }

    // Exteriors: Daggerfall's player only ever stands where it can get to from the start, and the inside of a closed
    // building (terrain floor, roof underside above, walls all round) is air nobody reaches. The dungeon hollow test reads
    // each wall face alone against half the layer, which misses a house wall under a tall gabled roof, so here the layers
    // are flooded from the start instead: across a face edge where the two layers overlap and the stacked walls on that
    // edge leave an opening of crouch height (at least two of three samples along the edge). Unreached layers become
    // solid, as the town raster removes unreachable cells. Returns the number of layers removed.
    static int XUnreachedLayers(V3 start, List<int> faceSig, List<List<int>> faceLoops, double[] faceArea, int[] faceOf,
        List<int> hFrom, List<int> hTo, List<double> px, List<double> py)
    {
        List<XInterval> Layers(int face) { lock (xSigLock) return faceSig[face] == 0 ? null : xSigLayers[faceSig[face]]; }
        int startFace = -1; double startArea = double.MaxValue;
        for (int f = 0; f < faceLoops.Count; f++)
        {
            if (faceArea[f] <= 0 || faceArea[f] >= startArea || Layers(f) == null) continue;
            bool inside = false;
            foreach (int h in faceLoops[f])
            {
                double x0 = px[hFrom[h]], y0 = py[hFrom[h]], x1 = px[hTo[h]], y1 = py[hTo[h]];
                if ((y0 > start.Y) != (y1 > start.Y) && start.X < x0 + (start.Y - y0) * (x1 - x0) / (y1 - y0)) inside = !inside;
            }
            if (inside) { startFace = f; startArea = faceArea[f]; }
        }
        if (startFace < 0) { Console.WriteLine("exterior reach: start is in no face, skipped"); return 0; }
        var reached = new HashSet<(int face, int layer)>();
        var queue = new Queue<(int face, int layer)>();
        var parent = new Dictionary<(int face, int layer), (int f, int k, int h)>();
        int startLayer = 0;
        var sl = Layers(startFace);
        for (int k = 0; k < sl.Count; k++) if (xPlanes[sl[k].FP].Z(start.X, start.Y) <= start.Z + XStep) startLayer = k;
        reached.Add((startFace, startLayer)); queue.Enqueue((startFace, startLayer));
        // Every layer open to the sky is reachable too (levitation, and the separate sites of one group have no ground
        // between them); a closed building's inside never is.
        for (int f = 0; f < faceLoops.Count; f++)
        {
            var ls = Layers(f);
            if (ls == null) continue;
            for (int k = 0; k < ls.Count; k++)
                if (XCeilingTexture(ls[k].CP) == "F_SKY1" && reached.Add((f, k))) queue.Enqueue((f, k));
        }
        // A loop with negative area is a hole in the face around it (a building's outline inside the street) and carries
        // that face's layout: link it to the smallest face of the same layout that contains it.
        var linked = new List<int>[faceLoops.Count];
        (double x0, double y0, double x1, double y1) Box(int f) =>
            (faceLoops[f].Min(h => px[hFrom[h]]), faceLoops[f].Min(h => py[hFrom[h]]), faceLoops[f].Max(h => px[hFrom[h]]), faceLoops[f].Max(h => py[hFrom[h]]));
        var boxes = Enumerable.Range(0, faceLoops.Count).Select(Box).ToArray();
        var bySig = Enumerable.Range(0, faceLoops.Count).Where(f => faceArea[f] > 0 && faceSig[f] != 0).ToLookup(f => faceSig[f]);
        for (int n = 0; n < faceLoops.Count; n++)
        {
            if (faceArea[n] >= 0 || faceSig[n] == 0) continue;
            var hb = boxes[n]; double qx = px[hFrom[faceLoops[n][0]]], qy = py[hFrom[faceLoops[n][0]]];
            int host = -1;
            foreach (int f in bySig[faceSig[n]])
            {
                var fb = boxes[f];
                if (fb.x0 > hb.x0 || fb.y0 > hb.y0 || fb.x1 < hb.x1 || fb.y1 < hb.y1 || (host >= 0 && faceArea[f] >= faceArea[host])) continue;
                bool inside = false;
                foreach (int h in faceLoops[f])
                {
                    double x0 = px[hFrom[h]], y0 = py[hFrom[h]], x1 = px[hTo[h]], y1 = py[hTo[h]];
                    if ((y0 > qy) != (y1 > qy) && qx < x0 + (qy - y0) * (x1 - x0) / (y1 - y0)) inside = !inside;
                }
                if (inside) host = f;
            }
            if (host < 0) continue;
            (linked[n] ??= new()).Add(host); (linked[host] ??= new()).Add(n);
        }
        while (queue.Count > 0)
        {
            var (f, k) = queue.Dequeue();
            var lf = Layers(f)[k];
            if (linked[f] != null)
                foreach (int g in linked[f])
                    if (reached.Add((g, k))) queue.Enqueue((g, k));
            foreach (int h in faceLoops[f])
            {
                int g = faceOf[h ^ 1];
                if (g < 0) continue;
                var lgs = Layers(g);
                if (lgs == null) continue;
                int a = hFrom[h], b = hTo[h];
                for (int m = 0; m < lgs.Count; m++)
                {
                    if (reached.Contains((g, m))) continue;
                    int open = 0;
                    foreach (double t in new[] { 0.25, 0.5, 0.75 })
                    {
                        double x = px[a] + (px[b] - px[a]) * t, y = py[a] + (py[b] - py[a]) * t;
                        double lo = Math.Max(xPlanes[lf.FP].Z(x, y), xPlanes[lgs[m].FP].Z(x, y));
                        double hi = Math.Min(xPlanes[lf.CP].Z(x, y), xPlanes[lgs[m].CP].Z(x, y));
                        double need = xReachOpening > 0 ? xReachOpening : XCrouch;
                        if (hi - lo >= need && XOpening(x, y, lo, hi, 2.0) >= need) open++;
                    }
                    if (open < 2) continue;
                    reached.Add((g, m)); queue.Enqueue((g, m)); parent[(g, m)] = (f, k, h);
                }
            }
        }
        // Diagnostic (DD_EXACT_REACH_TRACE="x,y"): how the flood got into the face holding that point.
        if (Environment.GetEnvironmentVariable("DD_EXACT_REACH_TRACE") is string trace)
        {
            var xy = trace.Split(','); // face id, layer (DD_EXACT_DEBUG_AT prints face ids)
            (int face, int layer) node = (int.Parse(xy[0]), int.Parse(xy[1]));
            for (int steps = 0; steps < 60 && parent.TryGetValue(node, out var p); steps++)
            {
                var l = Layers(node.face)[node.layer]; int a = hFrom[p.h], b = hTo[p.h];
                double mx = (px[a] + px[b]) / 2, my = (py[a] + py[b]) / 2;
                foreach (var w in xWalls.Where(w => Math.Min(w.X0, w.X1) < Math.Max(px[a], px[b]) + 12 && Math.Max(w.X0, w.X1) > Math.Min(px[a], px[b]) - 12
                    && Math.Min(w.Y0, w.Y1) < Math.Max(py[a], py[b]) + 12 && Math.Max(w.Y0, w.Y1) > Math.Min(py[a], py[b]) - 12).Distinct())
                    Console.WriteLine(FormattableString.Invariant($"reach trace:   wall {w.X0:F1},{w.Y0:F1}->{w.X1:F1},{w.Y1:F1} z {w.ZLo:F0}..{w.ZHi:F0} n {w.Nx:F2},{w.Ny:F2}"));
                var pl = Layers(p.f)[p.k];
                foreach (double t in new[] { 0.25, 0.5, 0.75 })
                {
                    double x = px[a] + (px[b] - px[a]) * t, y = py[a] + (py[b] - py[a]) * t;
                    double lo = Math.Max(xPlanes[pl.FP].Z(x, y), xPlanes[l.FP].Z(x, y)), hi = Math.Min(xPlanes[pl.CP].Z(x, y), xPlanes[l.CP].Z(x, y));
                    Console.WriteLine(FormattableString.Invariant($"reach trace:   sample {x:F1},{y:F1} lo {lo:F1} hi {hi:F1} opening {XOpening(x, y, lo, hi, 2.0):F1}"));
                }
                Console.WriteLine(FormattableString.Invariant($"reach trace: face {node.face} [{xPlanes[l.FP].Z(mx, my):F0}..{xPlanes[l.CP].Z(mx, my):F0}] from face {p.f}.{p.k} over {px[a]:F1},{py[a]:F1}->{px[b]:F1},{py[b]:F1}"));
                node = (p.f, p.k);
            }
        }
        var largestUnreached = Enumerable.Range(0, faceLoops.Count).Where(f => faceArea[f] > 0 && Layers(f) != null && !reached.Contains((f, 0)))
            .OrderByDescending(f => faceArea[f]).Take(3).ToList();
        // Parity (ExactParity.cs) samples only layers a player can reach: the inside of a closed building is free for
        // Daggerfall's capsule but nobody gets there, so it is not an invisible wall.
        var faceLayers = Enumerable.Range(0, faceLoops.Count).Select(Layers).ToArray();
        var locate = new Dictionary<(int, int), List<int>>();
        for (int f = 0; f < faceLoops.Count; f++)
            if (faceArea[f] > 0 && faceLayers[f] != null)
                for (int i = (int)Math.Floor(boxes[f].x0 / 256); i <= (int)Math.Floor(boxes[f].x1 / 256); i++)
                    for (int j = (int)Math.Floor(boxes[f].y0 / 256); j <= (int)Math.Floor(boxes[f].y1 / 256); j++)
                    { if (!locate.TryGetValue((i, j), out var l)) locate[(i, j)] = l = new(); l.Add(f); }
        xReachState = (x, y, z) =>
        {
            if (!locate.TryGetValue(((int)Math.Floor(x / 256), (int)Math.Floor(y / 256)), out var cands)) return -1;
            int best = -1;
            foreach (int f in cands)
            {
                if (best >= 0 && faceArea[f] >= faceArea[best]) continue;
                bool inside = false;
                foreach (int h in faceLoops[f])
                {
                    double x0 = px[hFrom[h]], y0 = py[hFrom[h]], x1 = px[hTo[h]], y1 = py[hTo[h]];
                    if ((y0 > y) != (y1 > y) && x < x0 + (y - y0) * (x1 - x0) / (y1 - y0)) inside = !inside;
                }
                if (inside) best = f;
            }
            if (best < 0) return -1;
            var ls = faceLayers[best];
            for (int k = 0; k < ls.Count; k++)
                if (Math.Abs(xPlanes[ls[k].FP].Z(x, y) - z) < 1.5) return reached.Contains((best, k)) ? 1 : 0;
            return -2;
        };
        xParityKeep = (x, y, z) => xReachState(x, y, z) != 0;
        int removed = 0;
        for (int f = 0; f < faceLoops.Count; f++)
        {
            var ls = Layers(f);
            if (ls == null || (faceArea[f] < 0 && linked[f] == null)) continue;
            var keep = ls.Where((v, k) => reached.Contains((f, k))).ToList();
            if (keep.Count == ls.Count) continue;
            removed += ls.Count - keep.Count;
            faceSig[f] = XSigOf(keep);
        }
        Console.WriteLine($"exterior reach: {reached.Count} layers reached from the start ({start.X:F0},{start.Y:F0} face {startFace} layer {startLayer} box {boxes[startFace].x0:F0},{boxes[startFace].y0:F0}..{boxes[startFace].x1:F0},{boxes[startFace].y1:F0}), {removed} unreached layers made solid");
        foreach (int f in largestUnreached)
            Console.WriteLine(FormattableString.Invariant($"exterior reach: largest unreached face {f} area {faceArea[f] / 2:F0} box {boxes[f].x0:F0},{boxes[f].y0:F0}..{boxes[f].x1:F0},{boxes[f].y1:F0}"));
        return removed;
    }

    static string XCeilingTexture(int plane) =>
        SkyCeiling.HasValue && xPlanes[plane].Flat && Math.Abs(xPlanes[plane].H - SkyCeiling.Value) < 0.01 ? "F_SKY1" : "CEIL3_5";

    static partial class City
    {
        // The running game's exact-shape exterior: the default on a --group conversion (towns, dungeon exteriors and the
        // wilderness margin around them all convert here), as for dungeons and interiors (owner, 2026-12-05); the grid
        // fallback with DD_GRID_SHAPE=1 (play-grid.bat) or --grid-shape (WantsExactShape, ExactShape.cs). --exact-town
        // asks for it on any town conversion.
        static bool WantsExactExterior(string[] args, int groupId) =>
            args.Contains("--exact-town") || (groupId >= 0 && WantsExactShape(args) && !args.Contains("--exact-exterior"));

        // Builds the exact map for the same area and returns its WAD, which replaces the town raster's map in the runtime
        // entry (MAPWAD). Everything else in the entry comes from the scene, not from the collision map, so it is the same
        // on both paths: the drawn meshes, gates (DFGATES), building doors (DDDOORS), flats and townspeople (DFFLATS) and
        // the world placement (DDTOWN). The raster still runs first: its start point seeds the exact reach flood.
        static string ExactExteriorMap(string[] args, Scene scene, string outDir, string slug, string mapName, int bx0, int bx1, int by0, int by1, double startX, double startY)
        {
            OutputMapName = mapName;
            var exactArgs = args.Where(a => a != "--fidelity" && a != "--span-exterior").Concat(new[] { "--exact-exterior", "--exact-no-metric" }).ToArray();
            SpanExterior(exactArgs, scene, outDir, slug, bx0, bx1, by0, by1, startX, startY);
            Console.WriteLine($"EXACTTOWN {slug} map {mapName}: the exact map replaces the raster map");
            return Path.Combine(outDir, "exact", slug + ".wad");
        }

        // tris already holds the town's colliders, terrain and sky cap (SpanExterior). Writes <out>/exact/<slug>.wad and
        // scores it with the exterior metric.
        static void ExactExterior(string[] args, Scene scene, string outDir, string slug, int bx0, int bx1, int by0, int by1, double startX, double startY)
        {
            string Arg(string name, string fallback) { int at = Array.IndexOf(args, name); return at >= 0 ? args[at + 1] : fallback; }
            if (Arg("--exact-debug-at", null) is string debugAt) Environment.SetEnvironmentVariable("DD_EXACT_DEBUG_AT", debugAt); // same as the variable
            xReachOpening = double.Parse(Arg("--exact-reach-opening", "0"), CultureInfo.InvariantCulture);
            xUnderside = double.Parse(Arg("--exact-underside", "4"), CultureInfo.InvariantCulture);
            ApplyWorldScale(false);
            string dir = Path.Combine(outDir, "exact");
            Directory.CreateDirectory(dir);
            var clock = Stopwatch.StartNew();
            // No dungeon zones outdoors: doors, water and trapdoors stay as the town path exports them.
            var stats = RunExactShape(dir, slug, new V3(startX, startY, -1e6), null, null, 0, "");
            double seconds = clock.Elapsed.TotalSeconds;
            Console.WriteLine(FormattableString.Invariant(
                $"EXACTEXT {slug} underside {xUnderside} all-tris {tris.Count} sectors {stats.sectors} lines {stats.lines} controls {stats.controls} seconds {seconds:F2}"));
            // Terrain steepness (degrees from flat) of the walkable terrain triangles, area weighted.
            var slopes = tris.Where(t => t.Instance == TerrainInstance).Select(t =>
            {
                var n = Cross(Sub(t.B, t.A), Sub(t.C, t.A)); double l = Math.Sqrt(Dot(n, n));
                return (deg: Math.Acos(Math.Min(1, Math.Abs(n.Z) / l)) * 180 / Math.PI, area: l / 2);
            }).OrderBy(s => s.deg).ToList();
            if (slopes.Count > 0)
            {
                double total = slopes.Sum(s => s.area), acc = 0, median = 0, p95 = 0;
                foreach (var s in slopes) { acc += s.area; if (median == 0 && acc >= total / 2) median = s.deg; if (p95 == 0 && acc >= total * 0.95) p95 = s.deg; }
                Console.WriteLine(FormattableString.Invariant(
                    $"TERRAINSLOPE {slug} triangles {slopes.Count} median {median:F1} p95 {p95:F1} max {slopes[^1].deg:F1} deg; over 20 deg {100 * slopes.Where(s => s.deg > 20).Sum(s => s.area) / total:F1}% of area"));
            }
            if (Arg("--exact-reach-check", null) is string check) { ExactReachCheck(args, check, startX, startY); return; } // ExactReachCheck.cs, test only
            if (args.Contains("--parity-reach")) { xParityKeep = CapsuleReachFilter(args, startX, startY); xParityFilter = "Daggerfall's capsule flood (ExactReachCheck.cs)"; }
            if (Arg("--exact-parity", null) is string parity) { exactParity = parity; RunExactParity(parity); return; } // ExactParity.cs, test only
            if (args.Contains("--exact-no-metric")) return;
            ExteriorMetric(Path.Combine(dir, slug + ".wad"), slug, dir, Arg("--fidelity-cache", null), scene, bx0, bx1, by0, by1, startX, startY);
        }
    }
}
