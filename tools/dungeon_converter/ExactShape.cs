// Exact-shape converter (--exact-shape): Doom collision built from the models' own faces, with no grid.
// See work/notes/20261202-225844.md. Collision only: no doors, actions, water, loot, pickups or route nodes.
//
// 1. Faces: every static triangle from LoadGeometry, with its exact plane. Vertical faces are kept as footprints.
// 2. Candidate lines (the plan view of everything that can change what a vertical line meets): the outline edges of
//    every non-vertical face, the footprint of every vertical face, the line where two non-vertical faces cross in
//    3D, and the line where the air between a floor face and a ceiling face reaches the walkable height.
// 3. Split all candidates where they meet, weld points closer than 0.1 unit.
// 4. Keep a piece only if the walkable air differs on its two sides, or it is a wall standing inside open air.
// 5. Weld: collapse kept pieces shorter than 1 unit (each point moves at most 1 unit).
// 6. Walk the faces of what is left. Each face takes the walkable layout ("signature") sampled inside it.
// 7. One Doom sector per connected piece of one signature; 3D floors for the solid between stacked layers, one
//    control sector per distinct slab, shared through sector tag lists.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;

static partial class Program
{
    static bool exactShape;
    // Sector light: exteriors (xUnderside > 0, ExactExterior.cs) use the town raster's 192, so sector-lit sprites
    // outdoors look as on the raster map; dungeons and interiors keep 176.
    static int XLight => xUnderside > 0 ? 192 : 176;

    // Exact shape is the default (owner, 2026-12-03). The grid path is the fallback: DD_GRID_SHAPE=1 (play-grid.bat) or
    // --grid-shape asks for it, as do the flags that only mean something on the grid. --exact-shape overrides the variable.
    static bool WantsExactShape(string[] args) => args.Contains("--exact-shape")
        || !(Environment.GetEnvironmentVariable("DD_GRID_SHAPE") == "1" || args.Contains("--grid-shape")
            || args.Contains("--grid-collision") || args.Contains("--plain-angled") || args.Contains("--debug-chains") || args.Contains("--parity"));

    sealed class XFace { public int Plane; public bool Up; public double Ax, Ay, Bx, By, Cx, Cy, MinX, MinY, MaxX, MaxY, MinZ, MaxZ; }
    sealed class XPlane { public double Gx, Gy, H; public bool Flat; public double Z(double x, double y) => Gx * x + Gy * y + H; }
    sealed class XWall { public double X0, Y0, X1, Y1, ZLo, ZHi, Nx, Ny; public uint Model; }
    record struct XInterval(double Lo, double Hi, int FP, int CP);

    static readonly List<XFace> xFaces = new();
    static readonly List<XPlane> xPlanes = new();
    static readonly List<XWall> xWalls = new();
    static readonly List<(double x0, double y0, double x1, double y1)> xEdges = new(); // outline edges of non-vertical faces
    static readonly Dictionary<(int, int), List<XFace>> xBuckets = new();
    static readonly Dictionary<(int, int), List<XWall>> xWallBuckets = new();
    const double XBucket = 64;
    static double XCrouch => 36 * PlayerScale.DoomUnitsPerDaggerfallUnit; // smallest air a Daggerfall body enters
    static double XStep => 24 * PlayerScale.DoomUnitsPerDaggerfallUnit;   // Daggerfall step height

    // Faces, planes, vertical footprints and outline edges from the loaded triangles.
    static void XLoadFaces()
    {
        xFaces.Clear(); xPlanes.Clear(); xWalls.Clear(); xUndersidePlane.Clear(); xEdges.Clear(); xBuckets.Clear(); xWallBuckets.Clear();
        var planeIds = new Dictionary<(long, long, long, long), int>();
        var edgeCount = new Dictionary<(int, int, long, long, long, long), int>();
        var edgeKeys = new List<((int, int, long, long, long, long) key, double x0, double y0, double x1, double y1)>();
        foreach (var t in tris)
        {
            double ux = t.B.X - t.A.X, uy = t.B.Y - t.A.Y, uz = t.B.Z - t.A.Z, vx = t.C.X - t.A.X, vy = t.C.Y - t.A.Y, vz = t.C.Z - t.A.Z;
            double nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, len = Math.Sqrt(nx * nx + ny * ny + nz * nz);
            if (len < 1e-9) continue;
            nx /= len; ny /= len; nz /= len;
            if (nx * t.N.X + ny * t.N.Y + nz * t.N.Z < 0) { nx = -nx; ny = -ny; nz = -nz; }
            var pts = new[] { t.A, t.B, t.C };
            if (Math.Abs(nz) < 1e-3)
            {
                double hx = -ny, hy = nx, hl = Math.Sqrt(hx * hx + hy * hy); hx /= hl; hy /= hl;
                var a = pts.MinBy(q => q.X * hx + q.Y * hy); var b = pts.MaxBy(q => q.X * hx + q.Y * hy);
                if ((b.X - a.X) * hx + (b.Y - a.Y) * hy < 0.25) continue;
                var w = new XWall { X0 = a.X, Y0 = a.Y, X1 = b.X, Y1 = b.Y, ZLo = pts.Min(q => q.Z), ZHi = pts.Max(q => q.Z), Nx = nx, Ny = ny, Model = t.Model };
                xWalls.Add(w);
                for (int i = (int)Math.Floor(Math.Min(w.X0, w.X1) / XBucket); i <= (int)Math.Floor(Math.Max(w.X0, w.X1) / XBucket); i++)
                    for (int j = (int)Math.Floor(Math.Min(w.Y0, w.Y1) / XBucket); j <= (int)Math.Floor(Math.Max(w.Y0, w.Y1) / XBucket); j++)
                    {
                        if (!xWallBuckets.TryGetValue((i, j), out var l)) xWallBuckets[(i, j)] = l = new();
                        l.Add(w);
                    }
                continue;
            }
            double d = nx * t.A.X + ny * t.A.Y + nz * t.A.Z;
            var key = ((long)Math.Round(nx * 2000), (long)Math.Round(ny * 2000), (long)Math.Round(nz * 2000), (long)Math.Round(d * 8));
            if (!planeIds.TryGetValue(key, out int pid))
            {
                pid = xPlanes.Count; planeIds[key] = pid;
                bool flat = Math.Abs(nz) > 0.99995;
                xPlanes.Add(flat ? new XPlane { Flat = true, H = (t.A.Z + t.B.Z + t.C.Z) / 3 } : new XPlane { Gx = -nx / nz, Gy = -ny / nz, H = d / nz });
            }
            var f = new XFace
            {
                Plane = pid, Up = nz > 0, Ax = t.A.X, Ay = t.A.Y, Bx = t.B.X, By = t.B.Y, Cx = t.C.X, Cy = t.C.Y,
                MinX = pts.Min(q => q.X), MaxX = pts.Max(q => q.X), MinY = pts.Min(q => q.Y), MaxY = pts.Max(q => q.Y), MinZ = pts.Min(q => q.Z), MaxZ = pts.Max(q => q.Z),
            };
            XAddFace(f);
            if (xUnderside > 0 && f.Up && t.Instance != TerrainInstance) XAddFace(XUndersideOf(f)); // ExactExterior.cs
            // Outline edges: an edge used twice by triangles of one model polygon is a fan diagonal, not an outline.
            for (int e = 0; e < 3; e++)
            {
                var p = pts[e]; var q = pts[(e + 1) % 3];
                long px = (long)Math.Round(p.X * 64), py = (long)Math.Round(p.Y * 64), qx = (long)Math.Round(q.X * 64), qy = (long)Math.Round(q.Y * 64);
                var k = (px, py).CompareTo((qx, qy)) < 0 ? (t.Instance, pid, px, py, qx, qy) : (t.Instance, pid, qx, qy, px, py);
                edgeCount[k] = edgeCount.TryGetValue(k, out int c) ? c + 1 : 1;
                edgeKeys.Add((k, p.X, p.Y, q.X, q.Y));
            }
        }
        foreach (var (k, x0, y0, x1, y1) in edgeKeys)
            if (edgeCount[k] == 1) xEdges.Add((x0, y0, x1, y1));
    }

    // Trapdoor shafts with no Daggerfall surface under the tile get a flat floor at the hidden pillar's base, or
    // BottomlessPitDepth down (the grid's FloorBottomlessPits): Doom needs a floor, and without one the closed tile's
    // column reads as solid. Map writing only; the parity test's model side does not call this.
    static int XFloorShafts()
    {
        int added = 0;
        foreach (var (x0, x1, y0, y1, top, block, next) in trapdoorFootprints)
        {
            double cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
            bool any = xBuckets.TryGetValue(((int)Math.Floor(cx / XBucket), (int)Math.Floor(cy / XBucket)), out var list)
                && list.Any(f => cx >= f.MinX && cx <= f.MaxX && cy >= f.MinY && cy <= f.MaxY && XInside(f, cx, cy) && xPlanes[f.Plane].Z(cx, cy) <= top + 1);
            if (any) continue;
            double z = HiddenMoverBase(x0, x1, y0, y1, top, block, next) ?? top - BottomlessPitDepth;
            int pid = xPlanes.Count;
            xPlanes.Add(new XPlane { Flat = true, H = z });
            foreach (var (ax, ay, bx, by, qx, qy) in new[] { (x0, y0, x1, y0, x1, y1), (x0, y0, x1, y1, x0, y1) })
            {
                var f = new XFace { Plane = pid, Up = true, Ax = ax, Ay = ay, Bx = bx, By = by, Cx = qx, Cy = qy, MinX = x0, MaxX = x1, MinY = y0, MaxY = y1, MinZ = z, MaxZ = z };
                xFaces.Add(f);
                for (int i = (int)Math.Floor(x0 / XBucket); i <= (int)Math.Floor(x1 / XBucket); i++)
                    for (int j = (int)Math.Floor(y0 / XBucket); j <= (int)Math.Floor(y1 / XBucket); j++)
                    {
                        if (!xBuckets.TryGetValue((i, j), out var l)) xBuckets[(i, j)] = l = new();
                        l.Add(f);
                    }
            }
            xEdges.Add((x0, y0, x1, y0)); xEdges.Add((x1, y0, x1, y1)); xEdges.Add((x1, y1, x0, y1)); xEdges.Add((x0, y1, x0, y0));
            added++;
        }
        return added;
    }

    static bool XInside(XFace f, double x, double y)
    {
        double d1 = (f.Bx - f.Ax) * (y - f.Ay) - (f.By - f.Ay) * (x - f.Ax);
        double d2 = (f.Cx - f.Bx) * (y - f.By) - (f.Cy - f.By) * (x - f.Bx);
        double d3 = (f.Ax - f.Cx) * (y - f.Cy) - (f.Ay - f.Cy) * (x - f.Cx);
        return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0));
    }

    [ThreadStatic] static List<(double z, bool up, int plane)> xHits;

    // The air on the vertical line at (x, y): each interval runs from an up-facing face to the next down-facing face.
    // Two floors in a row (overlapping models): the upper one starts the air. Two ceilings in a row: the lower one ends it.
    static List<XInterval> XColumn(double x, double y)
    {
        var hits = xHits ??= new();
        hits.Clear();
        if (xBuckets.TryGetValue(((int)Math.Floor(x / XBucket), (int)Math.Floor(y / XBucket)), out var list))
            foreach (var f in list)
                if (x >= f.MinX && x <= f.MaxX && y >= f.MinY && y <= f.MaxY && XInside(f, x, y))
                    hits.Add((xPlanes[f.Plane].Z(x, y), f.Up, f.Plane));
        hits.Sort((a, b) => a.z != b.z ? a.z.CompareTo(b.z) : a.up.CompareTo(b.up)); // at one height, a ceiling ends before a floor starts
        var result = new List<XInterval>();
        int open = -1; double openZ = 0;
        foreach (var h in hits)
        {
            if (h.up) { open = h.plane; openZ = h.z; }
            else if (open >= 0) { if (h.plane != open) result.Add(new XInterval(openZ, h.z, open, h.plane)); open = -1; }
        }
        return result;
    }

    static List<XInterval> XWalkable(List<XInterval> all) { all.RemoveAll(i => i.Hi - i.Lo < XCrouch); return all; }

    static readonly Dictionary<string, int> xSigIds = new();
    static readonly List<List<XInterval>> xSigLayers = new();
    static readonly object xSigLock = new();

    // Signature id of the walkable layout at (x, y); 0 is solid or outside.
    static int XSig(double x, double y)
    {
        var w = XWalkable(XColumn(x, y));
        w.RemoveAll(v => XBehindWall(x, y, v));
        return XSigOf(w);
    }

    static int XSigOf(List<XInterval> w)
    {
        if (w.Count == 0) return 0;
        string s = string.Join(";", w.Select(i => i.FP + "/" + i.CP));
        lock (xSigLock)
        {
            if (xSigIds.TryGetValue(s, out int id)) return id;
            if (xSigLayers.Count == 0) xSigLayers.Add(null);
            id = xSigLayers.Count; xSigIds[s] = id; xSigLayers.Add(w);
            return id;
        }
    }

    // Air just behind a wall face is inside a solid: model faces point at the air they bound, so a layer with a wall face
    // turned away from (x, y) right beside it, and no wall face turned towards it there (a thin wall made of two faces back
    // to back), is the hollow inside of a solid piece. The pillars of Privateer's Hold are open tubes of wall faces whose
    // inside otherwise reads as air from the base to the capital. Covers the layer from the step height up, or most of it.
    static bool XBehindWall(double x, double y, XInterval v) => XWallSide(x, y, v, 0.45) < 0;

    // -1: a wall face beside (x, y) covering layer v is turned away from it, and none is turned towards it; +1: one is
    // turned towards it; 0: no such wall.
    static int XWallSide(double x, double y, XInterval v, double reach)
    {
        if (!xWallBuckets.TryGetValue(((int)Math.Floor(x / XBucket), (int)Math.Floor(y / XBucket)), out var list)) return 0;
        double lo = v.Lo, hi = v.Hi, need = 0.5 * (hi - lo - XStep);
        int side = 0;
        foreach (var w in list)
        {
            double dx = w.X1 - w.X0, dy = w.Y1 - w.Y0, l2 = dx * dx + dy * dy;
            double t = ((x - w.X0) * dx + (y - w.Y0) * dy) / l2;
            if (t < 0 || t > 1) continue;
            double ex = w.X0 + t * dx - x, ey = w.Y0 + t * dy - y;
            if (ex * ex + ey * ey > reach * reach) continue;
            if (Math.Min(hi, w.ZHi) - Math.Max(lo + XStep, w.ZLo) <= need) continue;
            if ((x - w.X0) * w.Nx + (y - w.Y0) * w.Ny < 0) side = -1; else return 1;
        }
        return side;
    }

    // A wall face standing inside open air at (x, y): blocks the body unless it is low enough to step over.
    // allLayers: true only if every stacked layer at (x, y) is blocked. A Doom blocking flag blocks at every height, so a
    // wall inside open air on one level would otherwise be an invisible wall on the levels above and below it.
    // allLayers also needs every layer *full*: the wall reaches down to less than a body height above the layer's floor.
    // A wall hanging from high up (an arch or lintel with room to walk under it) is not full; it gets a 3D-midtex band
    // (XPartialWall) instead of the flag, which would block under it too.
    static bool XBlockingWall(double x, double y, int sig, bool allLayers = false)
    {
        if (!allLayers)
        {
            if (sig == 0 || !xWallBuckets.TryGetValue(((int)Math.Floor(x / XBucket), (int)Math.Floor(y / XBucket)), out var list)) return false;
            List<XInterval> layers;
            lock (xSigLock) layers = xSigLayers[sig];
            foreach (var w in list)
            {
                if (!XNear(w, x, y)) continue;
                foreach (var v in layers)
                {
                    double lo = xPlanes[v.FP].Z(x, y), hi = xPlanes[v.CP].Z(x, y);
                    if (Math.Min(hi, w.ZHi) - Math.Max(lo + XStep, w.ZLo) > 0) return true;
                }
            }
            return false;
        }
        var s = XWallLayers(x, y, sig);
        return s != null && s.All(l => l.hit && l.full);
    }

    static bool XNear(XWall w,double x, double y)
    {
        double dx = w.X1 - w.X0, dy = w.Y1 - w.Y0, l2 = dx * dx + dy * dy;
        double t = ((x - w.X0) * dx + (y - w.Y0) * dy) / l2;
        if (t < 0 || t > 1) return false;
        double ex = w.X0 + t * dx - x, ey = w.Y0 + t * dy - y;
        return ex * ex + ey * ey <= 0.3 * 0.3;
    }

    // Per stacked layer at (x, y): its floor and ceiling, whether a wall face inside its open air blocks it (above the step),
    // the lowest bottom and highest top of those faces (clipped to the layer), and whether the wall is full (its bottom is
    // less than a body height above the floor, so nothing walks under it).
    static List<(double lo, double hi, bool hit, bool full, double wlo, double whi)> XWallLayers(double x, double y, int sig)
    {
        if (sig == 0 || !xWallBuckets.TryGetValue(((int)Math.Floor(x / XBucket), (int)Math.Floor(y / XBucket)), out var list)) return null;
        List<XInterval> layers;
        lock (xSigLock) layers = xSigLayers[sig];
        var res = new List<(double lo, double hi, bool hit, bool full, double wlo, double whi)>();
        foreach (var v in layers)
        {
            double lo = xPlanes[v.FP].Z(x, y), hi = xPlanes[v.CP].Z(x, y), wlo = double.MaxValue, whi = double.MinValue;
            foreach (var w in list)
            {
                if (!XNear(w, x, y) || Math.Min(hi, w.ZHi) - Math.Max(lo + XStep, w.ZLo) <= 0) continue;
                wlo = Math.Min(wlo, Math.Max(lo, w.ZLo)); whi = Math.Max(whi, Math.Min(hi, w.ZHi));
            }
            bool hit = wlo < double.MaxValue;
            res.Add((lo, hi, hit, hit && wlo < lo + PlayerScale.Height, wlo, whi));
        }
        return res;
    }

    // A wall face inside open air at (x, y) that blocks some stacked layers but not all: the heights it fills (each
    // blocking wall face clipped to the layer it stands in), for a 3D-midtex line that blocks only there. Null when no
    // layer is blocked, every layer is (the plain blocking flag does that), or the band would reach into a layer the
    // wall leaves open (layers above and below with an open one between; such a wall stays unflagged, as before).
    // Also a wall hanging with room to walk under it (not full, XWallLayers): its band starts at its own bottom.
    static (double lo, double hi)? XPartialWall(double x, double y, int sig)
    {
        var s = XWallLayers(x, y, sig);
        if (s == null || !s.Any(l => l.hit) || s.All(l => l.hit && l.full)) return null;
        double rlo = s.Where(l => l.hit).Min(l => l.wlo), rhi = s.Where(l => l.hit).Max(l => l.whi);
        // The band must leave every layer's walkable room open: all of a layer without a wall, under a hanging wall.
        foreach (var l in s)
        {
            if (l.full) continue;
            double top = l.hit ? l.wlo : l.hi;
            if (Math.Min(top, rhi) - Math.Max(l.lo + XStep, rlo) > 0) return null;
        }
        return (rlo, rhi);
    }

    // Every layer of signature a is also a layer of b (same floor and ceiling planes): b only adds layers.
    static bool XOnlyGains(int a, int b)
    {
        List<XInterval> la, lb;
        lock (xSigLock) { la = xSigLayers[a] ?? new List<XInterval>(); lb = xSigLayers[b]; }
        return la.All(v => lb.Any(w => w.FP == v.FP && w.CP == v.CP));
    }

    // A model wall face within a unit of the face's box, standing above the step in one of signature sig's layers: the
    // piece is a thin solid (a wall between two rooms), not a crack.
    static bool XWallsIn(List<int> loop, List<int> hFrom, List<int> hTo, List<double> px, List<double> py, int sig)
    {
        double x0 = loop.Min(h => px[hFrom[h]]) - 1, x1 = loop.Max(h => px[hFrom[h]]) + 1, y0 = loop.Min(h => py[hFrom[h]]) - 1, y1 = loop.Max(h => py[hFrom[h]]) + 1;
        List<XInterval> layers;
        lock (xSigLock) layers = xSigLayers[sig];
        for (int j = (int)Math.Floor(y0 / XBucket); j <= (int)Math.Floor(y1 / XBucket); j++)
            for (int i = (int)Math.Floor(x0 / XBucket); i <= (int)Math.Floor(x1 / XBucket); i++)
            {
                if (!xWallBuckets.TryGetValue((i, j), out var list)) continue;
                foreach (var w in list)
                {
                    if (Math.Max(w.X0, w.X1) < x0 || Math.Min(w.X0, w.X1) > x1 || Math.Max(w.Y0, w.Y1) < y0 || Math.Min(w.Y0, w.Y1) > y1) continue;
                    if (layers.Any(v => Math.Min(v.Hi, w.ZHi) - Math.Max(v.Lo + XStep, w.ZLo) > 0)) return true;
                }
            }
        return false;
    }

    // Signature sig's floors and ceilings stay within a step of their height at (mx, my) over every corner of the loop (a
    // steep sloped plane carried across a crack would put a floor or ceiling far off).
    static bool XPlanesHold(List<int> loop, List<int> hFrom, List<double> px, List<double> py, int sig, double mx, double my)
    {
        List<XInterval> layers;
        lock (xSigLock) layers = xSigLayers[sig];
        foreach (var v in layers)
        {
            double lo = xPlanes[v.FP].Z(mx, my), hi = xPlanes[v.CP].Z(mx, my);
            foreach (int h in loop)
                if (Math.Abs(xPlanes[v.FP].Z(px[hFrom[h]], py[hFrom[h]]) - lo) > XStep || Math.Abs(xPlanes[v.CP].Z(px[hFrom[h]], py[hFrom[h]]) - hi) > XStep) return false;
        }
        return true;
    }

    // Radius of the largest circle inside a face loop, on a 1-unit grid (small faces only).
    static double XInscribed(List<int> loop, List<int> hFrom, List<int> hTo, List<double> px, List<double> py)
    {
        double x0 = loop.Min(h => px[hFrom[h]]), x1 = loop.Max(h => px[hFrom[h]]), y0 = loop.Min(h => py[hFrom[h]]), y1 = loop.Max(h => py[hFrom[h]]);
        double best = 0;
        for (double y = y0 + 0.5; y < y1; y += 1)
            for (double x = x0 + 0.5; x < x1; x += 1)
            {
                bool inside = false; double d2 = double.MaxValue;
                foreach (int h in loop)
                {
                    double ax = px[hFrom[h]], ay = py[hFrom[h]], bx = px[hTo[h]], by = py[hTo[h]];
                    if ((ay > y) != (by > y) && x < ax + (y - ay) * (bx - ax) / (by - ay)) inside = !inside;
                    double dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
                    double t = l2 < 1e-12 ? 0 : Math.Clamp(((x - ax) * dx + (y - ay) * dy) / l2, 0, 1);
                    double ex = ax + t * dx - x, ey = ay + t * dy - y;
                    d2 = Math.Min(d2, ex * ex + ey * ey);
                }
                if (inside) best = Math.Max(best, Math.Sqrt(d2));
            }
        return best;
    }

    // Partial-wall bands of the map's boundary lines, by unordered vertex pair (set in RunExactShape, read by the merge
    // and the writer).
    static readonly Dictionary<(int, int), (double lo, double hi)> xLineBand = new();
    static (int, int) XKey(int a, int b) => a < b ? (a, b) : (b, a);

    // Line set: collinear pieces within 0.15 unit share one exact line.
    sealed class XLine { public double Ux, Uy, Off; public List<(double a, double b)> Spans = new(); }

    // Gameplay zones that split sectors on an exact map: the door whose box holds a point (its sight blocker), and the
    // water line of the block it is in (the grid's AssignWater and ApplyDoors, asked of a point instead of a cell).
    static (int door, int water) XZone(double x, double y)
    {
        int door = -1;
        foreach (var d in doors) if (x > d.MinX && x < d.MaxX && y > d.MinY && y < d.MaxY) { door = d.Id; break; }
        int block = xAnyWater ? BlockAt((int)Math.Floor(x), (int)Math.Floor(y)) : -1;
        return (door, block >= 0 && blockWater[block] is int line ? line : NoWater);
    }
    static bool xAnyWater;

    // A thing's height above its sector floor (UDMF "height"). The grid's answer, or on an exact map the walkable layer
    // nearest the grid floor, measured from the exact layout's lowest floor there.
    static int ThingFloor(double x, double y, int spanF, int baseF)
    {
        if (!exactShape || xPlanes.Count == 0) return spanF - baseF;
        int sig = XSig(x, y);
        if (sig == 0) return spanF - baseF;
        List<XInterval> layers;
        lock (xSigLock) layers = xSigLayers[sig];
        double floor0 = xPlanes[layers[0].FP].Z(x, y);
        double best = layers.Select(v => xPlanes[v.FP].Z(x, y)).OrderBy(z => Math.Abs(z - spanF)).First();
        return Math.Max(0, (int)Math.Round(best - floor0));
    }

    static (int sectors, int lines, int controls, int doorsUsed) RunExactShape(string outDir, string slug, V3 start, List<Node> gridNodes, List<(int a, int b, bool door)> gridEdges, int gridStart, string points)
    {
        var sw = Stopwatch.StartNew();
        var times = new List<(string, double)>();
        void Mark(string stage) { times.Add((stage, sw.Elapsed.TotalMilliseconds)); sw.Restart(); }
        XLoadFaces();
        int shafts = XFloorShafts();
        if (shafts > 0) Console.WriteLine($"trapdoor shafts: {shafts} floored");
        Mark("faces");

        // 2. Candidate lines.
        var lines = new List<XLine>();
        var lineKeys = new Dictionary<(long, long), List<int>>();
        int candEdges = 0, candWalls = 0, candCross = 0, candReach = 0;
        void Add(double x0, double y0, double x1, double y1)
        {
            double dx = x1 - x0, dy = y1 - y0, l = Math.Sqrt(dx * dx + dy * dy);
            if (l < 0.25) return;
            double ang = Math.Atan2(dy, dx); if (ang < 0) ang += Math.PI; if (ang >= Math.PI) ang -= Math.PI;
            double ux = Math.Cos(ang), uy = Math.Sin(ang), off = -uy * x0 + ux * y0;
            long ak = (long)Math.Round(ang * 1800 / Math.PI) % 1800, ok = (long)Math.Round(off * 4);
            int found = -1;
            for (long da = -1; da <= 1 && found < 0; da++)
            {
                long ka = (ak + da + 1800) % 1800;
                for (long dof = -1; dof <= 1 && found < 0; dof++)
                {
                    // Lines near 0 and 180 degrees have opposite directions, so their offsets have opposite signs.
                    foreach (long ko in new[] { ok + dof, -ok + dof })
                        if (lineKeys.TryGetValue((ka, ko), out var ids))
                            foreach (int id in ids)
                            {
                                var L = lines[id];
                                if (Math.Abs(-L.Uy * x0 + L.Ux * y0 - L.Off) < 0.15 && Math.Abs(-L.Uy * x1 + L.Ux * y1 - L.Off) < 0.15) { found = id; break; }
                            }
                }
            }
            if (found < 0)
            {
                found = lines.Count; lines.Add(new XLine { Ux = ux, Uy = uy, Off = off });
                if (!lineKeys.TryGetValue((ak, ok), out var ids)) lineKeys[(ak, ok)] = ids = new();
                ids.Add(found);
            }
            var line = lines[found];
            double t0 = line.Ux * x0 + line.Uy * y0, t1 = line.Ux * x1 + line.Uy * y1;
            line.Spans.Add((Math.Min(t0, t1), Math.Max(t0, t1)));
        }
        foreach (var e in xEdges) { Add(e.x0, e.y0, e.x1, e.y1); candEdges++; }
        foreach (var w in xWalls) { Add(w.X0, w.Y0, w.X1, w.Y1); candWalls++; }
        // Zone outlines: door boxes and the edges of flooded blocks, so faces split where a door or water starts.
        void Box(double x0, double y0, double x1, double y1) { Add(x0, y0, x1, y0); Add(x1, y0, x1, y1); Add(x1, y1, x0, y1); Add(x0, y1, x0, y0); }
        foreach (var d in doors) Box(d.MinX, d.MinY, d.MaxX, d.MaxY);
        xAnyWater = blockWater.Any(w => w.HasValue);
        double blockSide = BlockSide * PlayerScale.DoomUnitsPerDaggerfallUnit;
        for (int b = 0; b < blockRects.Count && b < blockWater.Count; b++)
            if (blockWater[b].HasValue) Box(blockRects[b].x, blockRects[b].y, blockRects[b].x + blockSide, blockRects[b].y + blockSide);
        // Crossings and walkable-height lines, for each pair of non-vertical faces over the same ground.
        double crouch = XCrouch;
        foreach (var ((bi, bj), list) in xBuckets)
            for (int a = 0; a < list.Count; a++)
                for (int b = a + 1; b < list.Count; b++)
                {
                    var f = list[a]; var g = list[b];
                    if (f.Plane == g.Plane) continue;
                    double ox0 = Math.Max(f.MinX, g.MinX), oy0 = Math.Max(f.MinY, g.MinY), ox1 = Math.Min(f.MaxX, g.MaxX), oy1 = Math.Min(f.MaxY, g.MaxY);
                    if (ox0 > ox1 || oy0 > oy1) continue;
                    if ((int)Math.Floor(ox0 / XBucket) != bi || (int)Math.Floor(oy0 / XBucket) != bj) continue; // each pair once
                    var pf = xPlanes[f.Plane]; var pg = xPlanes[g.Plane];
                    double A = pf.Gx - pg.Gx, B = pf.Gy - pg.Gy;
                    if (A * A + B * B < 1e-12) continue; // parallel planes never cross
                    if (Math.Min(f.MaxZ, g.MaxZ) >= Math.Max(f.MinZ, g.MinZ) - 0.01 && XClip(f, g, A, B, pf.H - pg.H, out var s)) { Add(s.x0, s.y0, s.x1, s.y1); candCross++; }
                    if (f.Up != g.Up)
                    {
                        var up = f.Up ? f : g; var down = f.Up ? g : f; var pu = xPlanes[up.Plane]; var pd = xPlanes[down.Plane];
                        if (down.MinZ - up.MaxZ <= crouch && down.MaxZ - up.MinZ >= crouch
                            && XClip(f, g, pd.Gx - pu.Gx, pd.Gy - pu.Gy, pd.H - pu.H - crouch, out var r)) { Add(r.x0, r.y0, r.x1, r.y1); candReach++; }
                    }
                }
        var segs = new List<(double x0, double y0, double x1, double y1)>();
        foreach (var L in lines)
        {
            L.Spans.Sort();
            double s = L.Spans[0].a, e = L.Spans[0].b;
            void Emit() => segs.Add((L.Ux * s - L.Uy * L.Off, L.Uy * s + L.Ux * L.Off, L.Ux * e - L.Uy * L.Off, L.Uy * e + L.Ux * L.Off));
            foreach (var (a, b) in L.Spans.Skip(1)) { if (a <= e + 0.05) e = Math.Max(e, b); else { Emit(); s = a; e = b; } }
            Emit();
        }
        Mark("candidates");

        // 3. Split where pieces meet, weld points within 0.1.
        var pieces = XSplit(segs, out var px, out var py);
        Mark("split");

        // 4. Keep real boundaries.
        var keep = new List<(int a, int b, bool block)>();
        var zoneOnlyKeep = new HashSet<int>(); // kept only because a door or water zone starts there; same layout both sides
        var pieceBand = new Dictionary<int, (double lo, double hi)>(); // one-level walls: kept piece -> the heights it blocks
        xLineBand.Clear();
        // Single-threaded on purpose: signature ids and the order of kept pieces decide ties later, so the output must
        // not depend on thread timing (same input, byte-identical WAD).
        {
            var local = keep;
            for (int n = 0; n < pieces.Count; n++)
            {
                var (a, b) = pieces[n];
                double dx = px[b] - px[a], dy = py[b] - py[a], l = Math.Sqrt(dx * dx + dy * dy);
                double mx = (px[a] + px[b]) / 2, my = (py[a] + py[b]) / 2, e = Math.Min(0.25, l / 4), nx = -dy / l * e, ny = dx / l * e;
                int s1 = XSig(mx + nx, my + ny), s2 = XSig(mx - nx, my - ny);
                if (s1 != s2) local.Add((a, b, false));
                // Also in void: a doorway's floor seam inside a door box must be a face of its own, or it joins the solid
                // behind the walls and the sliver pass never bridges it.
                else if (XZone(mx + nx, my + ny) != XZone(mx - nx, my - ny)) { zoneOnlyKeep.Add(local.Count); local.Add((a, b, false)); }
                else if (XBlockingWall(mx, my, s1, allLayers: true)) local.Add((a, b, true));
                else if (XPartialWall(mx, my, s1) is { } band) { pieceBand[local.Count] = band; local.Add((a, b, false)); }
            }
        }
        Mark("classify");

        // 5. Weld: collapse kept pieces under 1 unit, shortest first, never moving a point more than 1 unit.
        int under2Before = keep.Count(k => Math.Sqrt((px[k.b] - px[k.a]) * (px[k.b] - px[k.a]) + (py[k.b] - py[k.a]) * (py[k.b] - py[k.a])) < 2);
        var degree = new Dictionary<int, int>();
        foreach (var (a, b, _) in keep) { degree[a] = degree.GetValueOrDefault(a) + 1; degree[b] = degree.GetValueOrDefault(b) + 1; }
        var parent = new Dictionary<int, int>();
        var members = new Dictionary<int, List<int>>(); // cluster root -> every original point merged into it
        int Find(int v) { while (parent.TryGetValue(v, out int p) && p != v) v = p; return v; }
        double Len(int a, int b) => Math.Sqrt((px[b] - px[a]) * (px[b] - px[a]) + (py[b] - py[a]) * (py[b] - py[a]));
        // Loose ends too: a kept piece whose end touches no other kept piece is joined to the nearest kept point under
        // DangleReach away. Pieces from lines merged in step 2 can stop 0.13 short of the corner they belong to (#630439035,
        // -4612.5,820.37 and 820.50), and the open loop puts the room inside it outside every face.
        const double DangleReach = 0.6;
        var dangle = new List<(int a, int b)>();
        {
            var grid = new Dictionary<(long, long), List<int>>();
            foreach (var v in degree.Keys)
            {
                var c = ((long)Math.Floor(px[v] / DangleReach), (long)Math.Floor(py[v] / DangleReach));
                if (!grid.TryGetValue(c, out var l)) grid[c] = l = new();
                l.Add(v);
            }
            foreach (var (v, d) in degree)
            {
                if (d != 1) continue;
                long ci = (long)Math.Floor(px[v] / DangleReach), cj = (long)Math.Floor(py[v] / DangleReach);
                int best = -1; double bd = DangleReach;
                for (long di = -1; di <= 1; di++)
                    for (long dj = -1; dj <= 1; dj++)
                        if (grid.TryGetValue((ci + di, cj + dj), out var l))
                            foreach (int w in l)
                                if (w != v && Len(v, w) < bd) { bd = Len(v, w); best = w; }
                if (best >= 0) dangle.Add((v, best));
            }
        }
        foreach (var (a, b) in keep.Select(k => (k.a, k.b)).Concat(dangle).OrderBy(k => Len(k.Item1, k.Item2)))
        {
            int ra = Find(a), rb = Find(b);
            if (ra == rb || Len(ra, rb) >= 1) continue;
            if (degree[rb] > degree[ra] || (degree[rb] == degree[ra] && rb < ra)) (ra, rb) = (rb, ra);
            // Every original point of both clusters must stay under 1 unit from the surviving point.
            var ma = members.TryGetValue(ra, out var la) ? la : new List<int> { ra };
            var mb = members.TryGetValue(rb, out var lb) ? lb : new List<int> { rb };
            bool Fits(int keepAt) => ma.All(m => Len(m, keepAt) < 1) && mb.All(m => Len(m, keepAt) < 1);
            if (!Fits(ra)) { if (!Fits(rb)) continue; (ra, rb) = (rb, ra); (ma, mb) = (mb, ma); }
            parent[rb] = ra; degree[ra] += degree[rb];
            ma.AddRange(mb); members[ra] = ma; members.Remove(rb);
        }
        var edges = new Dictionary<(int, int), bool>();
        var layoutEdges = new HashSet<(int, int)>(); // edges with at least one piece that is a real layout or wall boundary
        var edgeBand = new Dictionary<(int, int), (double lo, double hi)>();
        // The weld moves points up to 1 unit, so a welded point can land on another piece's middle (two parallel lines
        // 0.75 apart, #6634853 x -4080 and -4080.75: a 144-unit edge then overlapped three shorter edges on the same
        // line and the corridor beside them joined the void face). Each piece is split at every welded point within
        // OnLine of it, so the graph stays planar.
        const double OnLine = 0.15, Cell = 16;
        var rootGrid = new Dictionary<(long, long), List<int>>();
        foreach (int r in keep.SelectMany(k => new[] { Find(k.a), Find(k.b) }).Distinct())
        {
            var c = ((long)Math.Floor(px[r] / Cell), (long)Math.Floor(py[r] / Cell));
            if (!rootGrid.TryGetValue(c, out var l)) rootGrid[c] = l = new();
            l.Add(r);
        }
        int splitOnLine = 0;
        for (int n = 0; n < keep.Count; n++)
        {
            var (a0, b0, block) = keep[n];
            int a = Find(a0), b = Find(b0);
            if (a == b) continue;
            var chain = new List<(double t, int v)> { (0, a), (1, b) };
            double dx = px[b] - px[a], dy = py[b] - py[a], l2 = dx * dx + dy * dy, len = Math.Sqrt(l2);
            for (long i = (long)Math.Floor((Math.Min(px[a], px[b]) - OnLine) / Cell); i <= (long)Math.Floor((Math.Max(px[a], px[b]) + OnLine) / Cell); i++)
                for (long j = (long)Math.Floor((Math.Min(py[a], py[b]) - OnLine) / Cell); j <= (long)Math.Floor((Math.Max(py[a], py[b]) + OnLine) / Cell); j++)
                    if (rootGrid.TryGetValue((i, j), out var cell))
                        foreach (int v in cell)
                        {
                            if (v == a || v == b) continue;
                            double t = ((px[v] - px[a]) * dx + (py[v] - py[a]) * dy) / l2;
                            if (t * len < OnLine || (1 - t) * len < OnLine) continue;
                            if (Math.Abs((px[v] - px[a]) * dy - (py[v] - py[a]) * dx) / len < OnLine) chain.Add((t, v));
                        }
            if (chain.Count > 2) { chain.Sort(); splitOnLine += chain.Count - 2; }
            for (int c = 1; c < chain.Count; c++)
            {
                int u = chain[c - 1].v, w = chain[c].v;
                if (u == w) continue;
                var k = u < w ? (u, w) : (w, u);
                edges[k] = edges.GetValueOrDefault(k) || block;
                if (!zoneOnlyKeep.Contains(n)) layoutEdges.Add(k);
                if (pieceBand.TryGetValue(n, out var pb))
                    edgeBand[k] = edgeBand.TryGetValue(k, out var eb) ? (Math.Min(eb.lo, pb.lo), Math.Max(eb.hi, pb.hi)) : pb;
            }
        }
        Console.WriteLine($"weld: {dangle.Count} loose ends paired with a point under 0.6 away, {splitOnLine} pieces split at a welded point on them");
        int under2After = edges.Keys.Count(k => Len(k.Item1, k.Item2) < 2);
        double maxMove = members.Count == 0 ? 0 : members.Max(kv => kv.Value.Max(m => Len(m, kv.Key)));
        Mark("weld");

        // 6. Faces.
        var verts = edges.Keys.SelectMany(k => new[] { k.Item1, k.Item2 }).Distinct().ToList();
        var outgoing = verts.ToDictionary(v => v, v => new List<int>());
        var hFrom = new List<int>(); var hTo = new List<int>();
        foreach (var (a, b) in edges.Keys) { outgoing[a].Add(hFrom.Count); hFrom.Add(a); hTo.Add(b); outgoing[b].Add(hFrom.Count); hFrom.Add(b); hTo.Add(a); }
        var posInFan = new int[hFrom.Count];
        foreach (var (v, fan) in outgoing)
        {
            fan.Sort((h1, h2) => Math.Atan2(py[hTo[h1]] - py[v], px[hTo[h1]] - px[v]).CompareTo(Math.Atan2(py[hTo[h2]] - py[v], px[hTo[h2]] - px[v])));
            for (int k = 0; k < fan.Count; k++) posInFan[fan[k]] = k;
        }
        int Next(int h) { int twin = h ^ 1; var fan = outgoing[hTo[h]]; return fan[(posInFan[twin] - 1 + fan.Count) % fan.Count]; }
        var faceOf = new int[hFrom.Count]; Array.Fill(faceOf, -1);
        var faceSig = new List<int>();
        var faceZone = new List<(int door, int water)>();
        var faceLoops = new List<List<int>>();
        int mixedFaces = 0, faceCount = 0;
        for (int h0 = 0; h0 < hFrom.Count; h0++)
        {
            if (faceOf[h0] >= 0) continue;
            int face = faceSig.Count; var loop = new List<int>();
            for (int h = h0; faceOf[h] < 0; h = Next(h)) { faceOf[h] = face; loop.Add(h); }
            faceLoops.Add(loop);
            // Majority of samples just inside the face, left of its longest edges.
            var votes = new Dictionary<int, int>();
            var zoneVotes = new Dictionary<(int, int), int>();
            // The weld can move a line up to 1 unit, so samples 0.3 inside an edge can fall across the true boundary.
            // Prefer samples at least 1.2 units from every edge of the loop; use the shallow ones only for slim faces.
            // The layout vote ignores zone-only edges (the layout is the same on both sides), so a door box or flooded
            // block edge does not change which samples decide a room's layout; the zone vote uses every edge.
            var layoutLoop = loop.Where(g => layoutEdges.Contains(hFrom[g] < hTo[g] ? (hFrom[g], hTo[g]) : (hTo[g], hFrom[g]))).ToList();
            if (layoutLoop.Count == 0) layoutLoop = loop;
            void Vote(List<int> edgeLoop, Action<double, double> add)
            {
                double EdgeDist(double x, double y)
                {
                    double best = double.MaxValue;
                    foreach (int g in edgeLoop)
                    {
                        double x0 = px[hFrom[g]], y0 = py[hFrom[g]], ddx = px[hTo[g]] - x0, ddy = py[hTo[g]] - y0, l2 = ddx * ddx + ddy * ddy;
                        double t = l2 < 1e-12 ? 0 : Math.Clamp(((x - x0) * ddx + (y - y0) * ddy) / l2, 0, 1);
                        double ex = x0 + t * ddx - x, ey = y0 + t * ddy - y; best = Math.Min(best, ex * ex + ey * ey);
                    }
                    return Math.Sqrt(best);
                }
                int added = 0;
                foreach (int h in edgeLoop.OrderByDescending(h => Len(hFrom[h], hTo[h])).Take(9))
                {
                    int a = hFrom[h], b = hTo[h]; double dx = px[b] - px[a], dy = py[b] - py[a], l = Math.Sqrt(dx * dx + dy * dy);
                    if (l < 3) continue;
                    foreach (double f in new[] { 0.25, 0.5, 0.75 })
                    {
                        double x = px[a] + dx * f - dy / l * 1.5, y = py[a] + dy * f + dx / l * 1.5;
                        if (EdgeDist(x, y) < 1.2) continue;
                        add(x, y); added++;
                    }
                }
                if (added == 0)
                    foreach (int h in edgeLoop.OrderByDescending(h => Len(hFrom[h], hTo[h])).Take(9))
                    {
                        int a = hFrom[h], b = hTo[h]; double dx = px[b] - px[a], dy = py[b] - py[a], l = Math.Sqrt(dx * dx + dy * dy);
                        double e = Math.Min(0.3, l / 4), x = (px[a] + px[b]) / 2 - dy / l * e, y = (py[a] + py[b]) / 2 + dx / l * e;
                        add(x, y);
                    }
            }
            Vote(layoutLoop, (x, y) => { int s = XSig(x, y); votes[s] = votes.GetValueOrDefault(s) + 1; });
            Vote(loop, (x, y) => { var z = XZone(x, y); zoneVotes[z] = zoneVotes.GetValueOrDefault(z) + 1; });
            var best = votes.OrderByDescending(v => v.Value).ThenBy(v => v.Key).First();
            if (votes.Count > 1) mixedFaces++;
            faceSig.Add(best.Key); faceCount++;
            faceZone.Add(zoneVotes.OrderByDescending(v => v.Value).ThenBy(v => v.Key).First().Key);
        }
        // Hollow solids: air inside a closed solid piece. Layers of neighbouring faces that overlap and are not split by a
        // wall face are joined into regions; a region whose outline is almost all wall faces turned away from it (and none
        // turned towards it) is the inside of a solid, such as the pillars of Privateer's Hold (open tubes of wall faces
        // over a sloped base, so their inside spans several faces). Its layers are removed.
        int hollow = 0;
        var sigVoted = faceSig.ToArray();
        var nodeId = new Dictionary<(int face, int layer), int>();
        var nodeKey = new List<(int face, int layer)>();
        var faceArea = new double[faceLoops.Count];
        for (int face = 0; face < faceLoops.Count; face++)
        {
            foreach (int h in faceLoops[face]) faceArea[face] += px[hFrom[h]] * py[hTo[h]] - px[hTo[h]] * py[hFrom[h]];
            if (faceSig[face] == 0 || faceArea[face] <= 0) continue;
            int n;
            lock (xSigLock) n = xSigLayers[faceSig[face]].Count;
            for (int k = 0; k < n; k++) { nodeId[(face, k)] = nodeKey.Count; nodeKey.Add((face, k)); }
        }
        var hup = Enumerable.Range(0, nodeKey.Count).ToArray();
        int FindNode(int v) { while (hup[v] != v) v = hup[v] = hup[hup[v]]; return v; }
        XInterval LayerAt(int face, int k, double x, double y)
        {
            XInterval v;
            lock (xSigLock) v = xSigLayers[faceSig[face]][k];
            return new XInterval(xPlanes[v.FP].Z(x, y), xPlanes[v.CP].Z(x, y), v.FP, v.CP);
        }
        var joined = new HashSet<(int, int)>(); // (half-edge, layer) pairs that joined across
        for (int h = 0; h < hFrom.Count; h++)
        {
            int f = faceOf[h], g = faceOf[h ^ 1];
            if (!nodeId.ContainsKey((f, 0)) || !nodeId.ContainsKey((g, 0))) continue;
            int a = hFrom[h], b = hTo[h]; double dx = px[b] - px[a], dy = py[b] - py[a], l = Math.Sqrt(dx * dx + dy * dy);
            if (l < 1e-6) continue;
            double mx = (px[a] + px[b]) / 2, my = (py[a] + py[b]) / 2;
            for (int k = 0; nodeId.ContainsKey((f, k)); k++)
                for (int m = 0; nodeId.ContainsKey((g, m)); m++)
                {
                    var lf = LayerAt(f, k, mx, my); var lg = LayerAt(g, m, mx, my);
                    if (Math.Min(lf.Hi, lg.Hi) - Math.Max(lf.Lo, lg.Lo) < XCrouch) continue;
                    double ix = mx - dy / l * 0.2, iy = my + dx / l * 0.2;
                    if (XWallSide(ix, iy, lf, 1.2) != 0) continue; // a wall stands on this edge
                    hup[FindNode(nodeId[(f, k)])] = FindNode(nodeId[(g, m)]);
                    joined.Add((h, k));
                }
        }
        var backLen = new Dictionary<int, double>(); var openLen = new Dictionary<int, double>(); var faced = new HashSet<int>();
        for (int h = 0; h < hFrom.Count; h++)
        {
            int f = faceOf[h];
            if (!nodeId.ContainsKey((f, 0))) continue;
            int a = hFrom[h], b = hTo[h]; double dx = px[b] - px[a], dy = py[b] - py[a], l = Math.Sqrt(dx * dx + dy * dy);
            if (l < 1e-6) continue;
            double ix = (px[a] + px[b]) / 2 - dy / l * 0.2, iy = (py[a] + py[b]) / 2 + dx / l * 0.2;
            for (int k = 0; nodeId.ContainsKey((f, k)); k++)
            {
                if (joined.Contains((h, k))) continue;
                int root = FindNode(nodeId[(f, k)]);
                int side = XWallSide(ix, iy, LayerAt(f, k, ix, iy), 1.2);
                if (side > 0) faced.Add(root);
                else if (side < 0) backLen[root] = backLen.GetValueOrDefault(root) + l;
                else openLen[root] = openLen.GetValueOrDefault(root) + l;
            }
        }
        var hollowRoots = backLen.Keys.Where(r => !faced.Contains(r) && backLen[r] >= 0.8 * (backLen[r] + openLen.GetValueOrDefault(r))).ToHashSet();
        foreach (var grp in nodeKey.Select((key, id) => (key, id)).Where(n => hollowRoots.Contains(FindNode(n.id))).GroupBy(n => n.key.face))
        {
            List<XInterval> layers;
            lock (xSigLock) layers = xSigLayers[faceSig[grp.Key]];
            var drop = grp.Select(n => n.key.layer).ToHashSet();
            faceSig[grp.Key] = XSigOf(layers.Where((v, k) => !drop.Contains(k)).ToList());
            hollow += drop.Count;
        }
        if (xUnderside > 0) hollow += XUnreachedLayers(start, faceSig, faceLoops, faceArea, faceOf, hFrom, hTo, px, py); // ExactExterior.cs

        // Slivers: a face under about 2 units wide (the strip between a stair's open edge and the next wall, or between
        // two models that almost meet) reads as solid at every height when its column has no floor. Daggerfall's body can
        // overhang it, because no face stands there; Doom's box cannot overhang solid. Such a face takes the layout of
        // the neighbour across its longest edge that has no blocking wall face on it.
        int slivers = 0;
        var sigBefore = faceSig.ToArray();
        for (int face = 0; face < faceLoops.Count; face++)
        {
            var loop = faceLoops[face];
            double area = 0, perim = 0;
            foreach (int h in loop) { area += px[hFrom[h]] * py[hTo[h]] - px[hTo[h]] * py[hFrom[h]]; perim += Len(hFrom[h], hTo[h]); }
            area /= 2;
            // Not a sliver (a strip w wide has area / perimeter about w / 2). A strip with no layout at all (no floor, no
            // faces: the seam under a doorway's frame, 2.25 wide in #630439035) is bridged up to 4 units; the blocking-wall
            // test below still keeps real thin walls.
            // Wider pieces too, if no body fits inside them (a crack in the floor between two models, up to 16 units wide
            // at one end in #83032363, 737,5609): such a piece may only gain layers it lacks, never change its own.
            bool crack = false;
            if (area <= 0) continue;
            if (area / perim >= (sigBefore[face] == 0 ? 2 : 1))
            {
                if (area > 4000 || XInscribed(loop, hFrom, hTo, px, py) >= PlayerScale.Radius) continue;
                crack = true;
            }
            int pick = -1; double pickFloor = 0;
            foreach (int h in loop.OrderByDescending(h => Len(hFrom[h], hTo[h])))
            {
                int other = faceOf[h ^ 1], os = sigBefore[other];
                if (os == 0 || os == sigBefore[face]) continue;
                double mx = (px[hFrom[h]] + px[hTo[h]]) / 2, my = (py[hFrom[h]] + py[hTo[h]]) / 2;
                if (crack && (!XOnlyGains(sigBefore[face], os) || XWallsIn(loop, hFrom, hTo, px, py, os) || !XPlanesHold(loop, hFrom, px, py, os, mx, my))) continue;
                if (XBlockingWall(mx, my, os) || (sigBefore[face] != 0 && XBlockingWall(mx, my, sigBefore[face]))) continue;
                if (sigBefore[face] != 0 && XLosesAir(sigBefore[face], os, mx, my)) continue; // door 8 of Privateer's Hold: the strip across a doorway kept its opening
                // A strip with no layout of its own takes the lowest floor among the neighbours it may join. Doom's box
                // standing across the strip reads the highest floor under it, so a strip given a higher step's floor
                // raises the floor over the lower steps beside it (#630439035, 192..240,594..595.5: a wall on its long
                // edge, so it took the top step's 945 across a 12-unit edge, over steps at 932..897).
                // The same for a strip whose layout the neighbour only adds to (a 1.5-wide strip between two flights
                // of the stairs in Privateer's Hold, 906..1012,940.5..942: its own layout is the floor and roof, solid
                // between; it took the landing's 612 over steps at 504..600): compare the lowest added floor.
                if (sigBefore[face] == 0 || XOnlyGains(sigBefore[face], os))
                {
                    double floor = double.MaxValue;
                    lock (xSigLock)
                    {
                        var own = sigBefore[face] == 0 ? new List<XInterval>() : xSigLayers[sigBefore[face]];
                        foreach (var w in xSigLayers[os])
                            if (!own.Any(v => v.FP == w.FP && v.CP == w.CP)) floor = Math.Min(floor, xPlanes[w.FP].Z(mx, my));
                    }
                    if (pick < 0 || floor < pickFloor - 0.5) { pick = os; pickFloor = floor; }
                    continue;
                }
                if (pick < 0) pick = os;
                break;
            }
            if (pick >= 0) { faceSig[face] = pick; slivers++; }
        }
        // Holes: a closed loop that touches no other line (a door box floating in a 9-unit doorway, a nested piece of
        // the plane graph) gives its own outer boundary as a face of negative area. Its layout vote samples only a thin
        // band around the loop and can tie, which goes to "no layout" and rings the loop with one-sided walls (the
        // doorways of Privateer's Hold doors 26, 36, 46, 51 were sealed so). Such a face is part of the face around it:
        // it takes that face's layout, zone and sector.
        var holeOwner = new Dictionary<int, int>();
        {
            var locate = XFaceLocator(faceLoops, faceArea, faceSig.Select(_ => 1).ToList(), hFrom, hTo, px, py, smallest: true);
            for (int face = 0; face < faceLoops.Count; face++)
            {
                if (faceArea[face] >= 0) continue;
                int h = faceLoops[face].OrderByDescending(g => Len(hFrom[g], hTo[g])).First();
                double dx = px[hTo[h]] - px[hFrom[h]], dy = py[hTo[h]] - py[hFrom[h]], l = Math.Sqrt(dx * dx + dy * dy);
                if (l < 1e-6) continue;
                double sx = (px[hFrom[h]] + px[hTo[h]]) / 2 - dy / l * 0.3, sy = (py[hFrom[h]] + py[hTo[h]]) / 2 + dx / l * 0.3; // left: the face's side
                int owner = locate(sx, sy);
                if (owner < 0 || owner == face) continue;
                holeOwner[face] = owner;
            }
            foreach (var (hole, owner0) in holeOwner)
            {
                int owner = owner0;
                for (int k = 0; k < 8 && holeOwner.TryGetValue(owner, out int up); k++) owner = up;
                holeOwner[hole] = owner;
                faceSig[hole] = faceSig[owner]; faceZone[hole] = faceZone[owner];
            }
        }
        Console.WriteLine($"holes: {holeOwner.Count} hole faces joined to the face around them");
        Mark("faces-walk");
        XDebugFaces(faceLoops, faceArea, faceSig, sigBefore, sigVoted, faceZone, hFrom, hTo, px, py, layoutEdges);

        // 7. Sectors and lines. One sector per connected piece of one signature, as today's map has one per connected
        // region: Doom wakes monsters by sector, so disjoint rooms must not share one.
        var faceParent = Enumerable.Range(0, faceSig.Count).ToArray();
        int FindFace(int f) { while (faceParent[f] != f) f = faceParent[f] = faceParent[faceParent[f]]; return f; }
        for (int h = 0; h < hFrom.Count; h += 2)
            if (faceSig[faceOf[h]] != 0 && faceSig[faceOf[h]] == faceSig[faceOf[h + 1]] && faceZone[faceOf[h]] == faceZone[faceOf[h + 1]]) faceParent[FindFace(faceOf[h])] = FindFace(faceOf[h + 1]);
        foreach (var (hole, owner) in holeOwner)
            if (faceSig[hole] != 0) faceParent[FindFace(hole)] = FindFace(owner); // one sector with the face around it
        var rootSector = new Dictionary<int, int>();
        var sectorSigs = new List<int>();
        var sectorZones = new List<(int door, int water)>();
        int SectorOf(int face)
        {
            if (faceSig[face] == 0) return -1;
            int r = FindFace(face);
            if (!rootSector.TryGetValue(r, out int s)) { rootSector[r] = s = sectorSigs.Count; sectorSigs.Add(faceSig[face]); sectorZones.Add(faceZone[face]); }
            return s;
        }
        var outLines = new List<(int a, int b, int front, int back, bool block)>();
        for (int h = 0; h < hFrom.Count; h += 2)
        {
            int sl = SectorOf(faceOf[h]), sr = SectorOf(faceOf[h + 1]);
            var ek = XKey(hFrom[h], hTo[h]);
            bool block = edges[ek];
            bool banded = !block && sl >= 0 && sr >= 0 && edgeBand.ContainsKey(ek);
            if (sl == sr && !banded && (!block || sl < 0)) continue;
            // UDMF front is on the right of v1 -> v2; the face of half-edge a->b is on its left, so v1 = b, v2 = a.
            int v1 = hTo[h], v2 = hFrom[h], front = sl, back = sr;
            if (front < 0) { (v1, v2, front, back) = (v2, v1, back, front); }
            if (banded) xLineBand[ek] = edgeBand[ek];
            outLines.Add((v1, v2, front, back, block || back < 0));
        }
        int beforeMerge = outLines.Count;
        outLines = XMergeCollinear(outLines, px, py);
        string wadPath = Path.Combine(outDir, slug + ".wad");
        // DD_EXACT_GRID_NODES=1 keeps the grid's node lattice (nudged and refloored), for comparison.
        bool gridLattice = Environment.GetEnvironmentVariable("DD_EXACT_GRID_NODES") == "1";
        string built = gridLattice ? points : XBuildNodes(points, start, faceLoops, faceArea, faceSig, faceZone, hFrom, hTo, px, py);
        string nudged = XNudgeNodes(built, outLines, px, py, sectorSigs, out int nodesMoved, out int nodesStuck);
        nudged = XRefloorNodes(nudged, faceLoops, faceArea, faceSig, hFrom, hTo, px, py, out int nodesRefloored, out int nodesVoid);
        if (dropCensus) XDropCensus(nudged, slug); // DropCensus.cs, diagnostic only
        if (!string.IsNullOrEmpty(points))
            Console.WriteLine($"route nodes ({(gridLattice ? "grid lattice" : "built from the exact map")}): {nodesMoved} pushed clear of exact walls, {nodesStuck} could not be cleared; {nodesRefloored} floors moved to the exact map's layer, {nodesVoid} over no standable layer");
        var (ctrlCount, lineCount, vertexCount, doorsUsed) = XWriteMap(wadPath, outLines, sectorSigs, sectorZones, px, py, start, gridNodes, gridEdges, gridStart, nudged);
        Mark("write-map");

        double total = times.Sum(t => t.Item2);
        Console.WriteLine($"exact shape: faces {xFaces.Count} non-vertical in {xPlanes.Count} planes, {xWalls.Count} vertical");
        Console.WriteLine($"candidates: {candEdges} outline edges, {candWalls} wall footprints, {candCross} 3D crossings, {candReach} walkable-height lines -> {lines.Count} lines, {segs.Count} segments");
        Console.WriteLine($"split: {pieces.Count} pieces; kept {keep.Count} ({keep.Count(k => k.block)} walls inside open air); under 2 units {under2Before} -> {under2After} after weld; largest weld move {maxMove:F2} units");
        Console.WriteLine($"faces: {faceCount}, of which mixed samples {mixedFaces}, slivers merged {slivers}, hollow layers removed {hollow}; signatures {xSigLayers.Count - 1}");
        Console.WriteLine($"map: sectors {sectorSigs.Count} + {ctrlCount} 3D-floor control sectors, linedefs {lineCount} (boundary {outLines.Count}, merged from {beforeMerge}), vertices {vertexCount}");
        Console.WriteLine("exact time ms: " + string.Join(", ", times.Select(t => $"{t.Item1} {t.Item2:F0}")) + $"; total {total:F0}");
        return (sectorSigs.Count, lineCount, ctrlCount, doorsUsed);
    }

    static string exactDebugAt; // --exact-debug-at, same as DD_EXACT_DEBUG_AT
    // Diagnostic (DD_EXACT_DEBUG_AT="x,y;x,y"): the faces whose loop contains each point, with area, layout and zone.
    static void XDebugFaces(List<List<int>> loops, double[] area, List<int> sig, int[] sigBeforeSliver, int[] sigVoted, List<(int door, int water)> zone,
        List<int> hFrom, List<int> hTo, List<double> px, List<double> py, HashSet<(int, int)> layoutEdges)
    {
        string at = Environment.GetEnvironmentVariable("DD_EXACT_DEBUG_AT");
        if (string.IsNullOrEmpty(at)) at = exactDebugAt;
        if (string.IsNullOrEmpty(at)) return;
        Console.WriteLine($"debug: {loops.Count} faces, points {at}");
        bool brief = Environment.GetEnvironmentVariable("DD_EXACT_DEBUG_BRIEF") == "1"; // only the "debug at" line per point
        if (at.StartsWith("@")) at = File.ReadAllText(at.Substring(1)).Replace("\r", "").Replace('\n', ';').Trim(';'); // one x,y per line
        // Leaks: edges of the outer face (most negative area) with model ground on the outer face's side. A loop that
        // does not close lets the room inside it join the outside.
        if (!brief)
        {
            int outer = Enumerable.Range(0, loops.Count).OrderBy(f => area[f]).First(), leaks = 0;
            foreach (int h in loops[outer])
            {
                double x0 = px[hFrom[h]], y0 = py[hFrom[h]], dx = px[hTo[h]] - x0, dy = py[hTo[h]] - y0, l = Math.Sqrt(dx * dx + dy * dy);
                if (l < 1e-6) continue;
                double sx = x0 + dx * 0.5 - dy / l * 1.5, sy = y0 + dy * 0.5 + dx / l * 1.5;
                if (XSig(sx, sy) == 0) continue;
                if (leaks++ < 60) Console.WriteLine($"debug   leak {x0:F2},{y0:F2} -> {px[hTo[h]]:F2},{py[hTo[h]]:F2} len {l:F1}; outer side {sx:F1},{sy:F1} has ground");
            }
            Console.WriteLine($"debug   leak edges on the outer face {outer}: {leaks}");
        }
        foreach (var p in at.Split(';'))
        {
            var xy = p.Split(','); double x = double.Parse(xy[0], System.Globalization.CultureInfo.InvariantCulture), y = double.Parse(xy[1], System.Globalization.CultureInfo.InvariantCulture);
            // Edges near the point (within 80), with the faces on each side, and any pair of them that cross without
            // a shared point (a graph that is not planar gives faces that miss parts of the ground).
            var near = new List<int>();
            for (int f = 0; f < (brief ? 0 : loops.Count); f++)
                foreach (int h in loops[f])
                {
                    if (hFrom[h] > hTo[h]) continue;
                    double x0 = px[hFrom[h]], y0 = py[hFrom[h]], ddx = px[hTo[h]] - x0, ddy = py[hTo[h]] - y0, l2 = ddx * ddx + ddy * ddy;
                    double t = l2 < 1e-12 ? 0 : Math.Clamp(((x - x0) * ddx + (y - y0) * ddy) / l2, 0, 1);
                    if (Math.Abs(x0 + t * ddx - x) < 80 && Math.Abs(y0 + t * ddy - y) < 80) near.Add(h);
                }
            int FaceOfH(int h) { for (int f = 0; f < loops.Count; f++) if (loops[f].Contains(h)) return f; return -1; }
            foreach (int h in near)
                Console.WriteLine($"debug   near {x},{y}: edge {px[hFrom[h]]:F2},{py[hFrom[h]]:F2} -> {px[hTo[h]]:F2},{py[hTo[h]]:F2} faces {FaceOfH(h)} | {FaceOfH(h ^ 1)}");
            for (int i = 0; i < near.Count; i++)
                for (int j = i + 1; j < near.Count; j++)
                {
                    int a = hFrom[near[i]], b = hTo[near[i]], c = hFrom[near[j]], d = hTo[near[j]];
                    if (a == c || a == d || b == c || b == d) continue;
                    double Cr(int o, int u, int v) => (px[u] - px[o]) * (py[v] - py[o]) - (py[u] - py[o]) * (px[v] - px[o]);
                    if (Cr(a, b, c) * Cr(a, b, d) < 0 && Cr(c, d, a) * Cr(c, d, b) < 0)
                        Console.WriteLine($"debug   CROSSING near {x},{y}: {px[a]:F2},{py[a]:F2}->{px[b]:F2},{py[b]:F2} x {px[c]:F2},{py[c]:F2}->{px[d]:F2},{py[d]:F2}");
                }
            for (int f = 0; f < loops.Count; f++)
            {
                bool inside = false;
                foreach (int h in loops[f])
                {
                    double x0 = px[hFrom[h]], y0 = py[hFrom[h]], x1 = px[hTo[h]], y1 = py[hTo[h]];
                    if ((y0 > y) != (y1 > y) && x < x0 + (y - y0) * (x1 - x0) / (y1 - y0)) inside = !inside;
                }
                if (!inside) continue;
                string Layers(int s) { lock (xSigLock) return s == 0 ? "none" : string.Join(" ", xSigLayers[s].Select(v => $"[{xPlanes[v.FP].Z(x, y):F0}..{xPlanes[v.CP].Z(x, y):F0}]")); }
                int zoneOnly = loops[f].Count(h => !layoutEdges.Contains(hFrom[h] < hTo[h] ? (hFrom[h], hTo[h]) : (hTo[h], hFrom[h])));
                double minX = loops[f].Min(h => px[hFrom[h]]), maxX = loops[f].Max(h => px[hFrom[h]]), minY = loops[f].Min(h => py[hFrom[h]]), maxY = loops[f].Max(h => py[hFrom[h]]);
                Console.WriteLine($"debug at {x},{y}: face {f} area {area[f] / 2:F0} edges {loops[f].Count} (zone-only {zoneOnly}) box {minX:F0},{minY:F0}..{maxX:F0},{maxY:F0} " +
                    $"sig {sig[f]} {Layers(sig[f])} (before slivers {Layers(sigBeforeSliver[f])}, voted {Layers(sigVoted[f])}) zone {zone[f]} model {Layers(XSig(x, y))}");
                if (!brief && loops[f].Count < 40)
                    foreach (int h in loops[f])
                    {
                        double x0 = px[hFrom[h]], y0 = py[hFrom[h]], dx = px[hTo[h]] - x0, dy = py[hTo[h]] - y0, l = Math.Sqrt(dx * dx + dy * dy);
                        double sx = x0 + dx * 0.5 - dy / l * 1.5, sy = y0 + dy * 0.5 + dx / l * 1.5;
                        Console.WriteLine($"debug   {x0:F2},{y0:F2} -> {px[hTo[h]]:F2},{py[hTo[h]]:F2} len {l:F1}; mid sample {sx:F1},{sy:F1}: {Layers(XSig(sx, sy))}");
                    }
            }
        }
    }

    // Clips the line A x + B y + C = 0 to the ground footprint of both triangles.
    static bool XClip(XFace f, XFace g, double A, double B, double C, out (double x0, double y0, double x1, double y1) seg)
    {
        seg = default;
        double n2 = A * A + B * B, ox = -A * C / n2, oy = -B * C / n2, n = Math.Sqrt(n2), dx = -B / n, dy = A / n;
        double t0 = double.NegativeInfinity, t1 = double.PositiveInfinity;
        foreach (var t in new[] { f, g })
        {
            double area = (t.Bx - t.Ax) * (t.Cy - t.Ay) - (t.By - t.Ay) * (t.Cx - t.Ax);
            if (Math.Abs(area) < 1e-9) return false;
            double sgn = Math.Sign(area);
            var p = new[] { (t.Ax, t.Ay), (t.Bx, t.By), (t.Cx, t.Cy) };
            for (int e = 0; e < 3; e++)
            {
                var (x0, y0) = p[e]; var (x1, y1) = p[(e + 1) % 3];
                // Inside where sgn * cross(edge, point - start) >= 0.
                double ex = x1 - x0, ey = y1 - y0;
                double c0 = sgn * (ex * (oy - y0) - ey * (ox - x0)), cd = sgn * (ex * dy - ey * dx);
                if (Math.Abs(cd) < 1e-12) { if (c0 < 0) return false; continue; }
                double tt = -c0 / cd;
                if (cd > 0) t0 = Math.Max(t0, tt); else t1 = Math.Min(t1, tt);
            }
        }
        if (t1 - t0 < 0.25) return false;
        seg = (ox + dx * t0, oy + dy * t0, ox + dx * t1, oy + dy * t1);
        return true;
    }

    // Splits segments at every crossing and T-junction; returns pieces as vertex pairs with points welded within 0.1.
    static List<(int a, int b)> XSplit(List<(double x0, double y0, double x1, double y1)> segs, out List<double> px, out List<double> py)
    {
        const double B = 64, Snap = 0.1;
        var buckets = new Dictionary<(int, int), List<int>>();
        for (int s = 0; s < segs.Count; s++)
        {
            var g = segs[s];
            // Pad by Snap: a line at x = -1e-9 and a segment ending at x = 0 must share a bucket, or their T-junction is
            // never split (bucket edges fall on multiples of 64, where block and door outlines lie).
            // Only the buckets the segment (extended by Snap at both ends) passes through, column by column: merged terrain
            // lines cross the whole map, and a diagonal one's bounding box is every bucket of it.
            double len = Math.Sqrt((g.x1 - g.x0) * (g.x1 - g.x0) + (g.y1 - g.y0) * (g.y1 - g.y0)), e = len > 0 ? Snap / len : 0;
            double ax = g.x0 - (g.x1 - g.x0) * e, ay = g.y0 - (g.y1 - g.y0) * e, bx = g.x1 + (g.x1 - g.x0) * e, by = g.y1 + (g.y1 - g.y0) * e;
            double xlo = Math.Min(ax, bx), xhi = Math.Max(ax, bx);
            for (int i = (int)Math.Floor((xlo - Snap) / B); i <= (int)Math.Floor((xhi + Snap) / B); i++)
            {
                double ylo = Math.Min(ay, by), yhi = Math.Max(ay, by);
                if (Math.Abs(bx - ax) > 1e-9)
                {
                    double c0 = Math.Max(xlo, i * B - Snap), c1 = Math.Min(xhi, (i + 1) * B + Snap);
                    double y0c = ay + (by - ay) * (c0 - ax) / (bx - ax), y1c = ay + (by - ay) * (c1 - ax) / (bx - ax);
                    ylo = Math.Min(y0c, y1c); yhi = Math.Max(y0c, y1c);
                }
                for (int j = (int)Math.Floor((ylo - Snap) / B); j <= (int)Math.Floor((yhi + Snap) / B); j++)
                {
                    if (!buckets.TryGetValue((i, j), out var l)) buckets[(i, j)] = l = new();
                    l.Add(s);
                }
            }
        }
        var cuts = segs.Select(_ => new List<double> { 0, 1 }).ToArray();
        var seen = new HashSet<long>();
        foreach (var l in buckets.Values)
            for (int a = 0; a < l.Count; a++)
                for (int b = a + 1; b < l.Count; b++)
                {
                    int sa = Math.Min(l[a], l[b]), sb = Math.Max(l[a], l[b]);
                    if (!seen.Add((long)sa * segs.Count + sb)) continue; // each pair once
                    var p = segs[sa]; var q = segs[sb];
                    double rx = p.x1 - p.x0, ry = p.y1 - p.y0, sx = q.x1 - q.x0, sy = q.y1 - q.y0;
                    double den = rx * sy - ry * sx, lp = Math.Sqrt(rx * rx + ry * ry), lq = Math.Sqrt(sx * sx + sy * sy);
                    if (Math.Abs(den) < 1e-9 * lp * lq) continue;
                    double u = ((q.x0 - p.x0) * sy - (q.y0 - p.y0) * sx) / den, v = ((q.x0 - p.x0) * ry - (q.y0 - p.y0) * rx) / den;
                    double eu = Snap / lp, ev = Snap / lq;
                    if (u < -eu || u > 1 + eu || v < -ev || v > 1 + ev) continue;
                    if (u > eu && u < 1 - eu) cuts[sa].Add(u);
                    if (v > ev && v < 1 - ev) cuts[sb].Add(v);
                }
        // Weld: points within Snap become one vertex.
        var ptsX = new List<double>(); var ptsY = new List<double>();
        var cell = new Dictionary<(long, long), List<int>>();
        var rep = new List<int>();
        int Point(double x, double y)
        {
            long ci = (long)Math.Floor(x / (2 * Snap)), cj = (long)Math.Floor(y / (2 * Snap));
            for (long di = -1; di <= 1; di++)
                for (long dj = -1; dj <= 1; dj++)
                    if (cell.TryGetValue((ci + di, cj + dj), out var near))
                        foreach (int id in near)
                            if ((ptsX[id] - x) * (ptsX[id] - x) + (ptsY[id] - y) * (ptsY[id] - y) <= Snap * Snap) return id;
            int n = ptsX.Count; ptsX.Add(x); ptsY.Add(y);
            if (!cell.TryGetValue((ci, cj), out var c)) cell[(ci, cj)] = c = new();
            c.Add(n);
            return n;
        }
        var pieces = new HashSet<(int, int)>();
        for (int s = 0; s < segs.Count; s++)
        {
            var g = segs[s]; var c = cuts[s]; c.Sort();
            int prev = Point(g.x0, g.y0);
            for (int k = 1; k < c.Count; k++)
            {
                if (c[k] - c[k - 1] < 1e-9) continue;
                int cur = Point(g.x0 + (g.x1 - g.x0) * c[k], g.y0 + (g.y1 - g.y0) * c[k]);
                if (cur != prev) pieces.Add(prev < cur ? (prev, cur) : (cur, prev));
                prev = cur;
            }
        }
        px = ptsX; py = ptsY;
        return pieces.ToList();
    }

    // Joins boundary lines that meet end to end in a straight line with the same sectors on each side.
    static List<(int a, int b, int front, int back, bool block)> XMergeCollinear(List<(int a, int b, int front, int back, bool block)> lines, List<double> px, List<double> py)
    {
        var alive = lines.Select(_ => true).ToArray();
        var list = lines.ToArray();
        var at = new Dictionary<int, List<int>>();
        for (int n = 0; n < list.Length; n++) { foreach (int v in new[] { list[n].a, list[n].b }) { if (!at.TryGetValue(v, out var l)) at[v] = l = new(); l.Add(n); } }
        foreach (var (v, ids) in at)
        {
            var live = ids.Where(i => alive[i]).ToList();
            if (live.Count != 2) continue;
            int i1 = live[0], i2 = live[1];
            var L1 = list[i1]; var L2 = list[i2];
            if (L1.b != v) L1 = (L1.b, L1.a, L1.back, L1.front, L1.block);
            if (L2.a != v) L2 = (L2.b, L2.a, L2.back, L2.front, L2.block);
            if (L1.b != v || L2.a != v || L1.front != L2.front || L1.back != L2.back || L1.block != L2.block || L1.a == L2.b) continue;
            bool hasB1 = xLineBand.TryGetValue(XKey(L1.a, L1.b), out var b1), hasB2 = xLineBand.TryGetValue(XKey(L2.a, L2.b), out var b2);
            if (hasB1 != hasB2 || (hasB1 && b1 != b2)) continue; // a one-level wall keeps its own heights
            double ax = px[v] - px[L1.a], ay = py[v] - py[L1.a], bx = px[L2.b] - px[v], by = py[L2.b] - py[v];
            double la = Math.Sqrt(ax * ax + ay * ay), lb = Math.Sqrt(bx * bx + by * by);
            if (Math.Abs(ax * by - ay * bx) / (la * lb) > 0.002 || ax * bx + ay * by <= 0) continue;
            var merged = (L1.a, L2.b, L1.front, L1.back, L1.block);
            if (merged.front < 0) merged = (L2.b, L1.a, L1.back, L1.front, L1.block);
            if (hasB1) xLineBand[XKey(merged.Item1, merged.Item2)] = b1;
            list[i1] = merged; alive[i2] = false;
            at[L2.b].Remove(i2); at[L2.b].Add(i1);
        }
        return list.Where((_, i) => alive[i]).ToList();
    }

    // DFPOINTS with its start line ("S node x y floor") moved to where the exact map puts the player. Kept apart from
    // the grid's start search so the start-stuck fix can replace it in one place.
    static string XStartLine(string points, V3 start, double standZ)
    {
        if (string.IsNullOrEmpty(points) || !points.StartsWith("S ")) return points ?? "";
        int eol = points.IndexOf('\n');
        var f = points.Substring(0, eol).Split(' ');
        return FormattableString.Invariant($"S {f[1]} {(int)Math.Round(start.X)} {(int)Math.Round(start.Y)} {(int)Math.Round(standZ)}") + points.Substring(eol);
    }

    // Route nodes on the exact map. The grid's nodes sit at cell centres, 12 units from the grid's walls; exact walls
    // fall off the grid, so a node can stand closer to a real wall than the player's half-width, which refuses its
    // edges and spawns things into the wall. Each node is pushed clear of the exact lines that block at its floor
    // (one-sided, blocking, or a far side with no standable layer there) by the square body's reach across each line,
    // moving at most about 17 units; a node that cannot be cleared that way keeps its place. Node ids and edges are
    // unchanged (floors are set afterwards by XRefloorNodes).
    static string XNudgeNodes(string points, List<(int a, int b, int front, int back, bool block)> lines, List<double> px, List<double> py,
        List<int> sectorSigs, out int moved, out int stuck)
    {
        moved = stuck = 0;
        if (string.IsNullOrEmpty(points)) return points ?? "";
        const double B = 64;
        double clear = PlayerScale.Radius + 1, accept = PlayerScale.Radius + 0.5, height = PlayerScale.Height;
        double reach = PlayerScale.Radius * Math.Sqrt(2) + 2, maxMove = reach + 1; // a diagonal line: the box corner
        var buckets = new Dictionary<(int, int), List<int>>();
        for (int n = 0; n < lines.Count; n++)
        {
            var l = lines[n];
            double x0 = Math.Min(px[l.a], px[l.b]) - reach, x1 = Math.Max(px[l.a], px[l.b]) + reach, y0 = Math.Min(py[l.a], py[l.b]) - reach, y1 = Math.Max(py[l.a], py[l.b]) + reach;
            for (int i = (int)Math.Floor(x0 / B); i <= (int)Math.Floor(x1 / B); i++)
                for (int j = (int)Math.Floor(y0 / B); j <= (int)Math.Floor(y1 / B); j++)
                {
                    if (!buckets.TryGetValue((i, j), out var list)) buckets[(i, j)] = list = new();
                    list.Add(n);
                }
        }
        bool Standable(int sector, double f, double x, double y)
        {
            List<XInterval> layers;
            lock (xSigLock) layers = xSigLayers[sectorSigs[sector]];
            foreach (var v in layers)
            {
                double lo = xPlanes[v.FP].Z(x, y), hi = xPlanes[v.CP].Z(x, y);
                if (lo <= f + XStep && hi > f + XStep && hi - Math.Max(lo, f) >= height) return true;
            }
            return false;
        }
        // The blocking line that intrudes most into the clearance (limit - 1 + box reach): its closest point, the
        // distance the node must keep from it, or null. Doom's body is a square box, so its reach across a slanted
        // line is radius * (|nx| + |ny|), up to 1.41 radius on a diagonal, not the radius.
        (double qx, double qy, double d, double nx, double ny, double need)? Nearest(double x, double y, double f, double limit)
        {
            if (!buckets.TryGetValue(((int)Math.Floor(x / B), (int)Math.Floor(y / B)), out var list)) return null;
            (double, double, double, double, double, double)? best = null; double worst = 0;
            foreach (int n in list)
            {
                var l = lines[n];
                double ax = px[l.a], ay = py[l.a], dx = px[l.b] - ax, dy = py[l.b] - ay, l2 = dx * dx + dy * dy;
                if (l2 < 1e-9) continue;
                double t = Math.Clamp(((x - ax) * dx + (y - ay) * dy) / l2, 0, 1), qx = ax + t * dx, qy = ay + t * dy;
                double d = Math.Sqrt((x - qx) * (x - qx) + (y - qy) * (y - qy));
                double len = Math.Sqrt(l2), need = limit - PlayerScale.Radius + PlayerScale.Radius * (Math.Abs(dx) + Math.Abs(dy)) / len;
                if (d >= need || need - d <= worst) continue;
                double cross = dx * (y - ay) - dy * (x - ax); // < 0: right of v1 -> v2, the UDMF front side
                int other = cross < 0 ? l.back : l.front;
                if (!l.block && other >= 0 && Standable(other, f, qx, qy)) continue;
                double nx = -dy / len, ny = dx / len; // left normal
                if (cross < 0) { nx = -nx; ny = -ny; }
                best = (qx, qy, d, nx, ny, need); worst = need - d;
            }
            return best;
        }
        var rows = points.Split('\n');
        for (int r = 0; r < rows.Length; r++)
        {
            string raw = rows[r];
            if (!raw.StartsWith("N ")) continue;
            var p = raw.Split(' ');
            double x0 = double.Parse(p[2], CultureInfo.InvariantCulture), y0 = double.Parse(p[3], CultureInfo.InvariantCulture), f = double.Parse(p[4], CultureInfo.InvariantCulture);
            double x = x0, y = y0;
            for (int it = 0; it < 6; it++)
            {
                var hit = Nearest(x, y, f, clear);
                if (hit == null) break;
                var h = hit.Value;
                double ux = h.d > 1e-6 ? (x - h.qx) / h.d : h.nx, uy = h.d > 1e-6 ? (y - h.qy) / h.d : h.ny;
                x = h.qx + ux * (h.need + 0.75); y = h.qy + uy * (h.need + 0.75); // 0.75: room for rounding to whole units
            }
            int rx = (int)Math.Round(x), ry = (int)Math.Round(y);
            if (rx == (int)x0 && ry == (int)y0) continue;
            double move = Math.Sqrt((rx - x0) * (rx - x0) + (ry - y0) * (ry - y0));
            if (move > maxMove || Nearest(rx, ry, f, accept) != null) { stuck++; continue; }
            p[2] = rx.ToString(CultureInfo.InvariantCulture); p[3] = ry.ToString(CultureInfo.InvariantCulture);
            rows[r] = string.Join(' ', p);
            moved++;
        }
        return string.Join('\n', rows);
    }

    // Route node heights on the exact map. Grid nodes carry the grid cell's floor and ceiling, which can be a step or
    // more off the exact map's layer at the same place (grid floor 804 where the models' floor is 768 in #630439035), so
    // the node's edges fail the height test and spawns land at the wrong height. Each node takes the floor and ceiling
    // of the exact face under it: the standable layer whose floor is nearest the grid floor, within MaxShift. A node
    // over no face or no standable layer keeps its numbers (counted as void).
    static string XRefloorNodes(string points, List<List<int>> faceLoops, double[] faceArea, List<int> faceSig, List<int> hFrom, List<int> hTo,
        List<double> px, List<double> py, out int moved, out int voids)
    {
        moved = voids = 0;
        if (string.IsNullOrEmpty(points)) return points ?? "";
        const double MaxShift = 64;
        var FaceAt = XFaceLocator(faceLoops, faceArea, faceSig, hFrom, hTo, px, py, smallest: true);
        var rows = points.Split('\n');
        for (int r = 0; r < rows.Length; r++)
        {
            if (!rows[r].StartsWith("N ")) continue;
            var p = rows[r].Split(' ');
            double x = double.Parse(p[2], CultureInfo.InvariantCulture), y = double.Parse(p[3], CultureInfo.InvariantCulture);
            int f = int.Parse(p[4], CultureInfo.InvariantCulture), c = int.Parse(p[5], CultureInfo.InvariantCulture);
            int face = FaceAt(x, y);
            if (face < 0) { voids++; continue; }
            List<XInterval> layers;
            lock (xSigLock) layers = xSigLayers[faceSig[face]];
            int bestF = 0, bestC = 0; double bestD = double.MaxValue;
            foreach (var v in layers)
            {
                double lo = xPlanes[v.FP].Z(x, y), hi = xPlanes[v.CP].Z(x, y), d = Math.Abs(lo - f);
                if (hi - lo < PlayerScale.Height || d > MaxShift || d >= bestD) continue;
                bestD = d; bestF = (int)Math.Round(lo); bestC = (int)Math.Round(hi);
            }
            if (bestD == double.MaxValue) { voids++; continue; }
            if (bestF == f && bestC == c) continue;
            p[4] = bestF.ToString(CultureInfo.InvariantCulture); p[5] = bestC.ToString(CultureInfo.InvariantCulture);
            rows[r] = string.Join(' ', p);
            moved++;
        }
        return string.Join('\n', rows);
    }

    // Route nodes built from the exact map instead of the grid's cells. A node stands at every lattice point (the grid's
    // node spacing and origin) on each layer of the exact face there with at least the actor's height of air. An edge
    // joins lattice neighbours when a walk in 3-unit samples along it keeps a layer with the actor's height of air in
    // common with the last one and never climbs more than the route step (drops are free, as in BuildNodes), and ends
    // on the target node's layer. A door zone on the node or along the walk marks it as a door. Replaces the N and E
    // lines and the start node id; every other line is kept. XNudgeNodes then clears the nodes of walls.
    static string XBuildNodes(string points, V3 start, List<List<int>> faceLoops, double[] faceArea, List<int> faceSig,
        List<(int door, int water)> faceZone, List<int> hFrom, List<int> hTo, List<double> px, List<double> py)
    {
        if (string.IsNullOrEmpty(points)) return points ?? "";
        var FaceAt = XFaceLocator(faceLoops, faceArea, faceSig, hFrom, hTo, px, py, smallest: true);
        int sp = 2 * cell;
        double air = ActorHeight;
        List<(double lo, double hi)> Layers(double x, double y, out bool door)
        {
            door = false;
            var list = new List<(double, double)>();
            int face = FaceAt(x, y);
            if (face < 0) return list;
            door = faceZone[face].door >= 0;
            List<XInterval> layers;
            lock (xSigLock) layers = xSigLayers[faceSig[face]];
            foreach (var v in layers) list.Add((xPlanes[v.FP].Z(x, y), xPlanes[v.CP].Z(x, y)));
            return list;
        }
        double x0 = px.Min(), x1 = px.Max(), y0 = py.Min(), y1 = py.Max();
        int i0 = (int)Math.Floor((x0 - minX) / sp), i1 = (int)Math.Ceiling((x1 - minX) / sp);
        int j0 = (int)Math.Floor((y0 - minY) / sp), j1 = (int)Math.Ceiling((y1 - minY) / sp);
        var nodes = new List<(int x, int y, int f, int c, bool door)>();
        var at = new Dictionary<(int, int), List<int>>();
        for (int j = j0; j <= j1; j++)
            for (int i = i0; i <= i1; i++)
            {
                int x = minX + i * sp, y = minY + j * sp;
                // A door box is thinner than the lattice: as BuildNodes, a node within a cell of a door zone is a door node.
                bool nearDoor = false;
                for (int dx = -1; dx <= 1 && !nearDoor; dx++)
                    for (int dy = -1; dy <= 1 && !nearDoor; dy++)
                    {
                        int face = FaceAt(x + dx * cell, y + dy * cell);
                        nearDoor = face >= 0 && faceZone[face].door >= 0;
                    }
                foreach (var (lo, hi) in Layers(x, y, out bool inDoor))
                {
                    bool door = inDoor || nearDoor;
                    if (hi - lo < air) continue;
                    int f = (int)Math.Round(lo), c = (int)Math.Round(hi);
                    if (!at.TryGetValue((i, j), out var list)) at[(i, j)] = list = new();
                    if (list.Any(n => nodes[n].f == f)) continue;
                    list.Add(nodes.Count);
                    nodes.Add((x, y, f, c, door));
                }
            }
        // The walk from node a toward the lattice neighbour cell (di, dj): the node it lands on, or -1.
        (int to, bool door) Walk(int a, int di, int dj, List<int> targets)
        {
            var n = nodes[a];
            double f = n.f, c = n.c; bool door = n.door;
            int steps = sp / 3;
            for (int k = 1; k <= steps; k++)
            {
                double x = n.x + di * sp * k / (double)steps, y = n.y + dj * sp * k / (double)steps;
                double bestOverlap = air, bf = 0, bc = 0; bool found = false;
                foreach (var (lo, hi) in Layers(x, y, out bool d))
                {
                    double overlap = Math.Min(c, hi) - Math.Max(f, lo);
                    if (lo - f > routeStep || hi - lo < air || overlap < bestOverlap) continue;
                    bestOverlap = overlap; bf = lo; bc = hi; found = true; door |= d;
                }
                if (!found) return (-1, false);
                f = bf; c = bc;
            }
            foreach (int m in targets) if (Math.Abs(nodes[m].f - f) <= 1) return (m, door);
            return (-1, false);
        }
        var edges = new HashSet<(int, int, bool)>();
        foreach (var ((i, j), list) in at)
            foreach (var (di, dj) in new[] { (1, 0), (0, 1), (-1, 0), (0, -1) })
            {
                if (!at.TryGetValue((i + di, j + dj), out var targets)) continue;
                foreach (int a in list)
                {
                    var (b, door) = Walk(a, di, dj, targets);
                    if (b >= 0) edges.Add((a, b, door));
                }
            }
        // Start node: nearest to the grid's start point (Program.FindStart's measure); XStartLine sets its coordinates.
        var head = points.Substring(0, Math.Max(0, points.IndexOf('\n'))).Split(' ');
        double sx = start.X, sy = start.Y, sz = head.Length >= 5 ? double.Parse(head[4], CultureInfo.InvariantCulture) : start.Z;
        int best = 0; double bestD = double.MaxValue;
        for (int n = 0; n < nodes.Count; n++)
        {
            double dx = nodes[n].x - sx, dy = nodes[n].y - sy, dz = nodes[n].f - sz, d = dx * dx + dy * dy + dz * dz * 4;
            if (d < bestD) { bestD = d; best = n; }
        }
        var text = new StringBuilder();
        foreach (var row in points.Split('\n'))
        {
            if (row.StartsWith("N ") || row.StartsWith("E ") || row.Length == 0) continue;
            if (row.StartsWith("S ")) { var f = row.Split(' '); f[1] = best.ToString(CultureInfo.InvariantCulture); text.Append(string.Join(' ', f)).Append('\n'); continue; }
            text.Append(row).Append('\n');
        }
        for (int n = 0; n < nodes.Count; n++)
        {
            var v = nodes[n];
            text.Append(FormattableString.Invariant($"N {n} {v.x} {v.y} {v.f} {v.c} {BlockAt(v.x, v.y)} {(v.door ? 1 : 0)}\n"));
        }
        foreach (var (a, b, door) in edges) text.Append(FormattableString.Invariant($"E {a} {b} {(door ? 1 : 0)}\n"));
        Console.WriteLine($"route nodes built from the exact map: {nodes.Count} nodes, {edges.Count} edges, start node {best}");
        return text.ToString();
    }

    // Whether taking layout 'to' in place of 'from' at (x, y) would fill air a body enters (a layer of 'from' at least
    // crouch height that no layer of 'to' overlaps by crouch height).
    static bool XLosesAir(int from, int to, double x, double y)
    {
        List<XInterval> a, b;
        lock (xSigLock) { a = xSigLayers[from]; b = xSigLayers[to]; }
        foreach (var u in a)
        {
            double lo = xPlanes[u.FP].Z(x, y), hi = xPlanes[u.CP].Z(x, y);
            if (hi - lo < XCrouch) continue;
            if (!b.Any(v => Math.Min(hi, xPlanes[v.CP].Z(x, y)) - Math.Max(lo, xPlanes[v.FP].Z(x, y)) >= XCrouch)) return true;
        }
        return false;
    }

    // Point to face: the faces of positive area whose include value is not 0, by their outer loop (64-unit buckets).
    // smallest: the smallest such face containing the point (a face inside another face's hole wins), else the first.
    static Func<double, double, int> XFaceLocator(List<List<int>> faceLoops, double[] faceArea, List<int> include, List<int> hFrom, List<int> hTo,
        List<double> px, List<double> py, bool smallest)
    {
        const double B = 64;
        var buckets = new Dictionary<(int, int), List<int>>();
        var box = new (double x0, double y0, double x1, double y1)[faceLoops.Count];
        for (int face = 0; face < faceLoops.Count; face++)
        {
            if (include[face] == 0 || faceArea[face] <= 0) continue;
            double x0 = double.MaxValue, y0 = double.MaxValue, x1 = double.MinValue, y1 = double.MinValue;
            foreach (int h in faceLoops[face]) { double x = px[hFrom[h]], y = py[hFrom[h]]; x0 = Math.Min(x0, x); x1 = Math.Max(x1, x); y0 = Math.Min(y0, y); y1 = Math.Max(y1, y); }
            box[face] = (x0, y0, x1, y1);
            for (int i = (int)Math.Floor(x0 / B); i <= (int)Math.Floor(x1 / B); i++)
                for (int j = (int)Math.Floor(y0 / B); j <= (int)Math.Floor(y1 / B); j++)
                {
                    if (!buckets.TryGetValue((i, j), out var list)) buckets[(i, j)] = list = new();
                    list.Add(face);
                }
        }
        return (x, y) =>
        {
            if (!buckets.TryGetValue(((int)Math.Floor(x / B), (int)Math.Floor(y / B)), out var list)) return -1;
            int best = -1;
            foreach (int face in list)
            {
                var b = box[face];
                if (x < b.x0 || x > b.x1 || y < b.y0 || y > b.y1) continue;
                if (best >= 0 && faceArea[face] >= faceArea[best]) continue;
                bool inside = false;
                foreach (int h in faceLoops[face])
                {
                    double ax = px[hFrom[h]], ay = py[hFrom[h]], bx = px[hTo[h]], by = py[hTo[h]];
                    if ((ay > y) != (by > y) && x < ax + (y - ay) * (bx - ax) / (by - ay)) inside = !inside;
                }
                if (!inside) continue;
                best = face;
                if (!smallest) break;
            }
            return best;
        };
    }

    static string XPlaneText(int plane, bool ceiling)
    {
        var p = xPlanes[plane];
        if (p.Flat) return "";
        double length = Math.Sqrt(p.Gx * p.Gx + p.Gy * p.Gy + 1), sign = ceiling ? 1 : -1;
        string name = ceiling ? "ceilingplane" : "floorplane";
        string F(double v) => v.ToString("R", CultureInfo.InvariantCulture);
        return $" {name}_a = {F(sign * p.Gx / length)}; {name}_b = {F(sign * p.Gy / length)}; {name}_c = {F(-sign / length)}; {name}_d = {F(sign * p.H / length)};";
    }

    static (int controls, int lines, int vertices, int doors) XWriteMap(string path, List<(int a, int b, int front, int back, bool block)> lines,
        List<int> sectorSigs, List<(int door, int water)> sectorZones, List<double> px, List<double> py, V3 start,
        List<Node> gridNodes, List<(int a, int b, bool door)> gridEdges, int gridStart, string points)
    {
        string F(double v) => v.ToString("0.0###", CultureInfo.InvariantCulture);
        var vid = new Dictionary<int, int>();
        var vtext = new StringBuilder();
        // Vertices snap to 1/64 unit. The scene's coordinates carry floating-point drift (up to about 0.001 unit, growing
        // away from the origin: 23231.9991 for 23232), so lines meant to be axis-aligned came out a hair skewed (14,856
        // on Daggerfall city). The node builder cut those into slivers whose minisegs join two sectors ("Found hack",
        // 20 pairs there), which the GL render hacks flooded until the stack overflowed. Welded points are at least
        // 0.1 apart and no point is within 0.05 of another line (tools/dungeon_converter/exact_seams.py), so a move of
        // at most 0.011 cannot merge points or cross lines.
        // Exteriors only (xUnderside > 0, ExactExterior.cs), where the seams were measured: dungeon and interior maps are
        // written as before, so dungeon saves made since batch 29 keep loading.
        static double Snap(double v) => xUnderside > 0 ? Math.Round(v * 64) / 64 : v;
        int V(int p) { if (!vid.TryGetValue(p, out int id)) { vid[p] = id = vid.Count; vtext.Append($"vertex {{ x = {F(Snap(px[p]))}; y = {F(Snap(py[p]))}; }}\n"); } return id; }
        var extraV = new List<(double x, double y)>();
        int VX(double x, double y) { int id = vid.Count + extraV.Count; extraV.Add((x, y)); return id; }
        var lineText = new StringBuilder(); var sideText = new StringBuilder(); var sectorText = new StringBuilder();
        int sides = 0, lineCount = 0;
        int Side(int sector, bool twoSided, string middle = "STONE2") { sideText.Append(twoSided ? $"sidedef {{ sector = {sector}; texturetop = \"STONE2\"; texturebottom = \"STONE2\"; }}\n" : $"sidedef {{ sector = {sector}; texturemiddle = \"{middle}\"; }}\n"); return sides++; }
        double minX = px.Min(), minY = py.Min(), maxX = px.Max();
        // Sloped planes come from floorplane_* / ceilingplane_*; their height field is only a reference, kept in range.
        string Height(int plane) => xPlanes[plane].Flat ? F(xPlanes[plane].H) : F(Math.Clamp(xPlanes[plane].Z((minX + maxX) / 2, minY), -32000, 32000));
        int banded = 0;
        foreach (var l in lines)
        {
            int v1 = V(l.a), v2 = V(l.b);
            if (l.back >= 0 && !l.block && xLineBand.TryGetValue(XKey(l.a, l.b), out var band))
            {
                // One-level wall: an invisible 3D midtexture solid from the wall's bottom to its top (whole units, rounded
                // outwards). STONE2 is 128 tall in every IWAD; scaled to the band's height and, bottom-pegged, placed from
                // the higher of the two sectors' floor reference heights (P_GetMidTexturePosition).
                double lo = Math.Floor(band.lo), hi = Math.Max(lo + 1, Math.Ceiling(band.hi));
                double peg = Math.Max(double.Parse(Height(xSigLayers[sectorSigs[l.front]][0].FP), CultureInfo.InvariantCulture),
                                      double.Parse(Height(xSigLayers[sectorSigs[l.back]][0].FP), CultureInfo.InvariantCulture));
                double scale = 128.0 / (hi - lo - 0.01); // render height RoundUp(128 / scale) = hi - lo
                int mf = sides++;
                sideText.Append(FormattableString.Invariant($"sidedef {{ sector = {l.front}; texturetop = \"STONE2\"; texturebottom = \"STONE2\"; texturemiddle = \"STONE2\"; scaley_mid = {scale:R}; offsety_mid = {(lo - peg) * scale:R}; }}\n"));
                lineText.Append($"linedef {{ v1 = {v1}; v2 = {v2}; sidefront = {mf}; sideback = {Side(l.back, true)}; twosided = true; midtex3d = true; dontpegbottom = true; alpha = 0.0; renderstyle = \"translucent\";{(xUnderside > 0 ? " zoneboundary = true;" : "")} }}\n");
                lineCount++; banded++;
                continue;
            }
            int sf = Side(l.front, l.back >= 0);
            string extra = l.back >= 0 ? $" sideback = {Side(l.back, true)}; twosided = true;{(l.block ? " blocking = true;" : "")}{(xUnderside > 0 ? " zoneboundary = true;" : "")}" : " blocking = true;"; // exteriors: as the town raster, keeps UZDoom's recursive sound-zone flood shallow
            lineText.Append($"linedef {{ v1 = {v1}; v2 = {v2}; sidefront = {sf};{extra} }}\n");
            lineCount++;
        }
        if (banded > 0) Console.WriteLine($"one-level walls: {banded} 3D-midtex lines");
        // 3D floors: one solid slab per distinct pair (lower layer's ceiling plane, upper layer's floor plane), shared by
        // every sector that has it through its tag list (UDMF id plus moreids).
        var slabTag = new Dictionary<(int, int), int>();
        var zoneTag = new Dictionary<(int sig, (int door, int water) zone), int>(); // door sight blockers and water volumes
        int sectors = 0, nextTag = 1;
        for (int si = 0; si < sectorSigs.Count; si++)
        {
            int sig = sectorSigs[si];
            var layers = xSigLayers[sig];
            var tags = new List<int>();
            for (int k = 0; k + 1 < layers.Count; k++)
            {
                var key = (layers[k].CP, layers[k + 1].FP);
                if (!slabTag.TryGetValue(key, out int tag)) slabTag[key] = tag = nextTag++;
                tags.Add(tag);
            }
            var zone = sectorZones[si];
            if (zone.door >= 0 || zone.water != NoWater)
            {
                if (!zoneTag.TryGetValue((sig, zone), out int tag)) zoneTag[(sig, zone)] = tag = nextTag++;
                tags.Add(tag);
            }
            string ids = tags.Count == 0 ? "" : $" id = {tags[0]};" + (tags.Count > 1 ? $" moreids = \"{string.Join(" ", tags.Skip(1))}\";" : "");
            sectorText.Append($"sector {{ heightfloor = {Height(layers[0].FP)}; heightceiling = {Height(layers[^1].CP)}; texturefloor = \"FLOOR0_1\"; textureceiling = \"{XCeilingTexture(layers[^1].CP)}\"; lightlevel = {XLight};{ids}{XPlaneText(layers[0].FP, false)}{XPlaneText(layers[^1].CP, true)} }}\n");
            sectors++;
        }
        int controls = 0; double cx = minX, cy = minY - 64;
        foreach (var ((lowerCeiling, upperFloor), tag) in slabTag)
        {
            int cs = sectors++;
            sectorText.Append($"sector {{ heightfloor = {Height(lowerCeiling)}; heightceiling = {Height(upperFloor)}; texturefloor = \"FLOOR0_1\"; textureceiling = \"CEIL3_5\"; lightlevel = {XLight};{XPlaneText(lowerCeiling, false)}{XPlaneText(upperFloor, true)} }}\n");
            int[] v = { VX(cx, cy), VX(cx, cy + 8), VX(cx + 8, cy + 8), VX(cx + 8, cy) };
            for (int e = 0; e < 4; e++)
            {
                string special = e == 0 ? $" special = 160; arg0 = {tag}; arg1 = 1; arg2 = 0; arg3 = 255;" : "";
                lineText.Append($"linedef {{ v1 = {v[e]}; v2 = {v[(e + 1) % 4]}; sidefront = {Side(cs, false)}; blocking = true;{special} }}\n");
                lineCount++;
            }
            controls++;
            cx += 16; if (cx > maxX) { cx = minX; cy -= 16; }
        }
        // Closed doors block sight only (type 3 non-solid + 16 not see-through, as WriteMap); collision is the door object.
        // Water is one swimmable volume per flooded layer.
        void Control(string floor, string ceiling, string planes, int targetTag, int id, int type, int alpha, int flags, string middle, string floorTex, string ceilTex)
        {
            int cs = sectors++;
            sectorText.Append($"sector {{ heightfloor = {floor}; heightceiling = {ceiling}; texturefloor = \"{floorTex}\"; textureceiling = \"{ceilTex}\"; lightlevel = {XLight};{(id > 0 ? $" id = {id};" : "")}{planes} }}\n");
            int[] v = { VX(cx, cy), VX(cx, cy + 8), VX(cx + 8, cy + 8), VX(cx + 8, cy) };
            for (int e = 0; e < 4; e++)
            {
                string special = e == 0 ? $" special = 160; arg0 = {targetTag}; arg1 = {type}; arg2 = {flags}; arg3 = {alpha};" : "";
                lineText.Append($"linedef {{ v1 = {v[e]}; v2 = {v[(e + 1) % 4]}; sidefront = {Side(cs, false, middle)}; blocking = true;{special} }}\n");
                lineCount++;
            }
            controls++;
            cx += 16; if (cx > maxX) { cx = minX; cy -= 16; }
        }
        int doorControlBase = nextTag + 1000;
        foreach (var d in doors) d.Control = doorControlBase + d.Id;
        var usedDoors = new SortedSet<int>();
        foreach (var ((sig, zone), tag) in zoneTag)
        {
            var layers = xSigLayers[sig];
            if (zone.door >= 0)
            {
                var d = doors[zone.door];
                double dcx = (d.MinX + d.MaxX) / 2, dcy = (d.MinY + d.MaxY) / 2;
                foreach (var v in layers)
                {
                    double lo = xPlanes[v.FP].Z(dcx, dcy), hi = xPlanes[v.CP].Z(dcx, dcy);
                    if (Math.Min(hi, d.MaxZ) - Math.Max(lo, d.MinZ) <= 16) continue;
                    double top = Math.Min(hi, d.MaxZ);
                    d.Height = (int)Math.Round(top - lo);
                    Control(F(lo), F(top), "", tag, d.Control, 19, 0, 0, "STONE2", "FLOOR0_1", "CEIL3_5");
                    usedDoors.Add(d.Id);
                }
            }
            if (zone.water != NoWater)
                foreach (var v in layers)
                {
                    var fp = xPlanes[v.FP]; var cp = xPlanes[v.CP];
                    if (fp.Flat && fp.H >= zone.water) continue;
                    bool toCeiling = cp.Flat && cp.H <= zone.water;
                    Control(Height(v.FP), toCeiling ? Height(v.CP) : zone.water.ToString(CultureInfo.InvariantCulture),
                        XPlaneText(v.FP, false) + (toCeiling ? XPlaneText(v.CP, true) : ""), tag, 0, WaterFloorType, WaterAlpha, WaterFloorFlags,
                        "-", "-", toCeiling ? "-" : WaterTexture);
                }
        }
        foreach (var (x, y) in extraV) vtext.Append($"vertex {{ x = {F(x)}; y = {F(y)}; }}\n");
        // Player start: on the layer under the entrance marker.
        var col = XWalkable(XColumn(start.X, start.Y));
        double baseZ = col.Count > 0 ? col[0].Lo : start.Z, standZ = baseZ;
        foreach (var c in col) if (c.Lo <= start.Z + XStep) standZ = c.Lo;
        var map = new StringBuilder("namespace = \"zdoom\";\n").Append(vtext).Append(lineText).Append(sideText).Append(sectorText);
        map.Append($"thing {{ x = {F(start.X)}; y = {F(start.Y)}; height = {F(standZ - baseZ)}; angle = 0; type = 1; skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; }}\n");
        if (gridNodes != null)
        {
            AppendEnemies(map);
            AppendPickups(map, gridNodes, gridEdges, gridStart);
        }
        var doorList = new StringBuilder();
        foreach (var id in usedDoors) doorList.Append($"D {doors[id].Control} {doors[id].Height} {doors[id].Block}\n");
        foreach (var d in doors) doorList.Append($"DC {d.Id} {d.Control}\n"); // door order matches DFDOORS
        string exactPoints = XStartLine(points, start, standZ);
        WriteWad(path, map.ToString(), exactPoints + doorList, OutputMapName);
        File.WriteAllText(Path.ChangeExtension(path, ".points.txt"), exactPoints); // the checks read node ids from here, as in the lump
        return (controls, lineCount, vid.Count + extraV.Count, usedDoors.Count);
    }
}
