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

    static string XCeilingTexture(int plane) =>
        SkyCeiling.HasValue && xPlanes[plane].Flat && Math.Abs(xPlanes[plane].H - SkyCeiling.Value) < 0.01 ? "F_SKY1" : "CEIL3_5";

    static partial class City
    {
        // tris already holds the town's colliders, terrain and sky cap (SpanExterior). Writes <out>/exact/<slug>.wad and
        // scores it with the exterior metric.
        static void ExactExterior(string[] args, Scene scene, string outDir, string slug, int bx0, int bx1, int by0, int by1, double startX, double startY)
        {
            string Arg(string name, string fallback) { int at = Array.IndexOf(args, name); return at >= 0 ? args[at + 1] : fallback; }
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
            ExteriorMetric(Path.Combine(dir, slug + ".wad"), slug, dir, Arg("--fidelity-cache", null), scene, bx0, bx1, by0, by1, startX, startY);
        }
    }
}
