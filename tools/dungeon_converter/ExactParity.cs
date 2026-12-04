// Point collision parity (test only, --exact-parity <dir>): what blocks a standing body in Daggerfall against what
// blocks it in UZDoom's real collision on a converted map. See exact_parity.py and work/notes/20261203-135151.md.
//
// Daggerfall side: the capsule test DungeonCaptureTest runs in Unity, repeated on the same model faces (Parity.cs;
// matched the real Unity flood on Privateer's Hold, 3 of 34,601 positions). Doom side: P_CheckPosition on a box.
// A capsule is round and Doom's box is square, so only clear cases count:
//   invisible wall:   Doom blocks a box of half-width R, but Daggerfall is free for a capsule that contains that box.
//   missing geometry: Doom is free for the box, but Daggerfall blocks a capsule that fits inside it.
//   missing floor:    Doom's floor under the body is more than a step below Daggerfall's floor (the body would fall).
// Both sides ignore anything lower than the step height above the floor, so a stair counts as free on both.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;

static partial class Program
{
    static string exactParity;
    static double exactParityPitch = 8;
    static int xParityExcluded;
    static string xParityFilter = "the converter's own reach flood (not an independent check)";

    static List<(double x, double y, double f)> ExactParitySamples(double height)
    {
        var list = new List<(double, double, double)>();
        double minX = xFaces.Min(f => f.MinX), maxX = xFaces.Max(f => f.MaxX), minY = xFaces.Min(f => f.MinY), maxY = xFaces.Max(f => f.MaxY);
        for (double y = minY + 3.13; y < maxY; y += exactParityPitch)
            for (double x = minX + 1.71; x < maxX; x += exactParityPitch)
                foreach (var v in XWalkable(XColumn(x, y)))
                    if (v.Hi - v.Lo >= height)
                    {
                        // ExactExterior.cs: exteriors skip layers the reach flood made solid (DD_PARITY_UNFILTERED=1 keeps them)
                        if (xParityKeep != null && Environment.GetEnvironmentVariable("DD_PARITY_UNFILTERED") != "1" && !xParityKeep(x, y, v.Lo)) { xParityExcluded++; continue; }
                        list.Add((x, y, v.Lo));
                    }
        if (xParityKeep != null) Console.WriteLine($"exact parity: {xParityExcluded} samples excluded as unreached by {xParityFilter}");
        return list;
    }

    static int RunExactParity(string dir)
    {
        XLoadFaces();
        IndexTris(tris);
        double r = PlayerScale.Radius, h = PlayerScale.Height, step = PlayerScale.Step;
        double big = r * Math.Sqrt(2) + 1, small = Math.Max(1, r - 2);
        bool DfBlocked(double x, double y, double f, double radius)
        {
            var a = new V3(x, y, f + step + radius);
            var b = new V3(x, y, f + Math.Max(step + radius, h - radius));
            return CapsuleBlocked(a, b, radius);
        }
        var samples = ExactParitySamples(h);
        Directory.CreateDirectory(dir);
        string answers = Path.Combine(dir, "doom_answers.txt");
        if (!File.Exists(answers))
        {
            var lump = new StringBuilder(FormattableString.Invariant($"B {r} {h} {step}\n"));
            foreach (var (x, y, f) in samples) lump.Append(FormattableString.Invariant($"Q {x:F2} {y:F2} {f + 1:F2}\n"));
            Directory.CreateDirectory(Path.Combine(dir, "lumps"));
            File.WriteAllText(Path.Combine(dir, "lumps", "DFXPARITY"), lump.ToString());
            Console.WriteLine($"exact parity: wrote {samples.Count} sample points (pitch {exactParityPitch}, body radius {r:F1}, height {h:F0}, step {step:F0})");
            return 0;
        }
        var doom = new Dictionary<int, (bool fits, double floor, double ceil, int line)>();
        foreach (var line in File.ReadLines(answers))
        {
            var p = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
            if (p.Length == 6 && p[0] == "DFXQ")
                doom[int.Parse(p[1])] = (p[2] == "1", double.Parse(p[3], CultureInfo.InvariantCulture), double.Parse(p[4], CultureInfo.InvariantCulture), int.Parse(p[5]));
        }
        int dfFree = 0, doomFree = 0, wall = 0, rim = 0, edge = 0, shape = 0, missing = 0, noFloor = 0, unclear = 0, unanswered = 0;
        // Ledge rim (body shape, not a wall): Doom's box fits with room for the body, but its floor is just over the step
        // (at most 3 more), and Daggerfall's model really has a floor at that height inside the box's footprint. The
        // capsule's round bottom overhangs such a ledge before touching it; Doom's flat box stands on it. Counted apart
        // from invisible walls (manager's call, 2026-12-03).
        bool LedgeRim(double x, double y, double f, bool fits, double floor, double ceil)
        {
            if (!fits || ceil < floor + h - 0.5 || floor > f + step + 3) return false;
            for (int i = -1; i <= 1; i++)
                for (int j = -1; j <= 1; j++)
                    if ((i != 0 || j != 0) && XWalkable(XColumn(x + i * r, y + j * r)).Any(v => Math.Abs(v.Lo - floor) <= 2)) return true;
            return false;
        }
        // Body shape: Daggerfall's own faces cut into Doom's box (half-width r, from the step height to the body's top,
        // 0.5 inside on every side). A body of Doom's square shape would be stopped in Daggerfall too; only the round
        // capsule slips past (a corner, a tapering passage, a ceiling sloping down at the box's edge). Doom is right for
        // its body there. Ledge rims are the same thing on a floor and are counted apart.
        bool BoxShape(double x, double y, double f)
        {
            var c = new V3(x, y, f + (step + h) / 2);
            double ex = r - 0.5, ez = (h - step) / 2 - 0.5;
            int i0 = (int)Math.Floor((x - r) / Bucket), i1 = (int)Math.Floor((x + r) / Bucket);
            int j0 = (int)Math.Floor((y - r) / Bucket), j1 = (int)Math.Floor((y + r) / Bucket);
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                    if (pIndex.TryGetValue((i, j), out var list))
                        foreach (int n in list)
                            if (TriBox(pTris[n], c, ex, ez)) return true;
            return false;
        }
        // Open edge (the world's edge, not a wall): part of Doom's box is over a column where Daggerfall's model has no
        // air at all, and the capsule touches no face. The model ends there without a face (a corridor end left open);
        // Daggerfall's player would walk out of the model into the void, and Doom's wall at the map's edge stops that.
        // Also a hole beside a level, with model above it (#83032363 face 628, 720..744,5380..5567: no floor face under
        // 1152 and no wall face at its edge): no air at the body's height there, and (tested first) no face in the box.
        bool OpenEdge(double x, double y, double f)
        {
            double z = f + step + 1;
            for (int i = -1; i <= 1; i++)
                for (int j = -1; j <= 1; j++)
                    if ((i != 0 || j != 0) && !XColumn(x + i * r, y + j * r).Any(v => v.Lo <= z && v.Hi >= z)) return true;
            return false;
        }
        var found = new List<(string kind, double x, double y, double f, string why)>();
        for (int n = 0; n < samples.Count; n++)
        {
            var (x, y, f) = samples[n];
            if (!doom.TryGetValue(n, out var d)) { unanswered++; continue; }
            bool dFree = d.fits && d.floor <= f + step + 0.5 && d.ceil >= f + h - 0.5;
            if (d.fits && d.floor < f - step) { noFloor++; found.Add(("missing floor", x, y, f, FormattableString.Invariant($"Doom floor {d.floor:F1}"))); continue; }
            if (dFree) doomFree++;
            bool freeBig = !DfBlocked(x, y, f, big), blockedSmall = DfBlocked(x, y, f, small);
            if (!blockedSmall) dfFree++;
            if (!dFree && freeBig && LedgeRim(x, y, f, d.fits, d.floor, d.ceil))
            {
                rim++;
                found.Add(("ledge rim", x, y, f, FormattableString.Invariant($"Doom floor {d.floor:F1} ceiling {d.ceil:F1}")));
            }
            else if (!dFree && freeBig && BoxShape(x, y, f))
            {
                shape++;
                found.Add(("body shape", x, y, f, !d.fits ? FormattableString.Invariant($"blocked by line {d.line}, floor {d.floor:F1} ceiling {d.ceil:F1}") : FormattableString.Invariant($"Doom floor {d.floor:F1} ceiling {d.ceil:F1}")));
            }
            else if (!dFree && freeBig && OpenEdge(x, y, f))
            {
                edge++;
                found.Add(("open edge", x, y, f, !d.fits ? FormattableString.Invariant($"blocked by line {d.line}, floor {d.floor:F1} ceiling {d.ceil:F1}") : FormattableString.Invariant($"Doom floor {d.floor:F1} ceiling {d.ceil:F1}")));
            }
            else if (!dFree && freeBig)
            {
                wall++;
                found.Add(("invisible wall", x, y, f, !d.fits ? FormattableString.Invariant($"blocked by line {d.line}, floor {d.floor:F1} ceiling {d.ceil:F1}") : FormattableString.Invariant($"Doom floor {d.floor:F1} ceiling {d.ceil:F1}")));
            }
            else if (dFree && blockedSmall) { missing++; found.Add(("missing geometry", x, y, f, FormattableString.Invariant($"Doom floor {d.floor:F1} ceiling {d.ceil:F1}"))); }
            else if (dFree == blockedSmall) unclear++;
        }
        // Missing geometry where only sloped faces touch the capsule: UZDoom reads a sloped floor's height where its box
        // crosses the sector line, not at the box's edge, so a box may overlap a steep slope that Daggerfall's capsule
        // touches. That is Doom's slope rule (work/backlog/exact-collision-gameplay-effects.md), not a missing face.
        IndexTris(tris.Where(t => { var nn = Cross(Sub(t.B, t.A), Sub(t.C, t.A)); double l = Math.Sqrt(Dot(nn, nn)); return l > 1e-9 && Math.Abs(nn.Z / l) < 1e-3; }).ToList());
        int slope = 0;
        for (int k = 0; k < found.Count; k++)
            if (found[k].kind == "missing geometry" && !DfBlocked(found[k].x, found[k].y, found[k].f, small))
            { found[k] = ("slope overlap", found[k].x, found[k].y, found[k].f, found[k].why); slope++; }
        missing -= slope;
        var report = new StringBuilder();
        report.AppendLine($"exact parity: {samples.Count} sample points (pitch {exactParityPitch}), {unanswered} without a Doom answer");
        report.AppendLine($"  Daggerfall free {dfFree}, Doom free {doomFree}, shape-ambiguous (near a wall, round vs square body) {unclear}");
        report.AppendLine($"  invisible walls (blocked in Doom, free in Daggerfall): {wall}");
        report.AppendLine($"  ledge rim (body shape: Doom's flat box stands on a real ledge 24..27 up that the round capsule overhangs): {rim}");
        report.AppendLine($"  body shape (Daggerfall's faces cut into Doom's square box; only the round capsule slips past): {shape}");
        report.AppendLine($"  open edge (Doom blocks where Daggerfall's model ends with no face, over the void): {edge}");
        report.AppendLine($"  missing geometry (free in Doom, blocked in Daggerfall): {missing}");
        report.AppendLine($"  slope overlap (free in Doom, only a sloped face touches Daggerfall's body; Doom's slope rule): {slope}");
        report.AppendLine($"  missing floor (Doom floor more than a step below Daggerfall's): {noFloor}");
        foreach (var g in found.GroupBy(m => m.kind))
        {
            var squares = g.GroupBy(m => ((int)Math.Floor(m.x / 64), (int)Math.Floor(m.y / 64), (int)Math.Floor(m.f / 64))).OrderByDescending(s => s.Count()).ToList();
            report.AppendLine($"  {g.Key}: {squares.Count} places (64-unit cubes), largest first:");
            foreach (var s in squares.Take(25))
            {
                var m = s.First();
                report.AppendLine(FormattableString.Invariant($"    {m.x:F0},{m.y:F0} floor {m.f:F0}: {s.Count()} samples ({m.why})"));
            }
        }
        File.WriteAllText(Path.Combine(dir, "exact_parity.txt"), report.ToString());
        File.WriteAllLines(Path.Combine(dir, "mismatches.txt"), found.Select(m => FormattableString.Invariant($"{m.kind}\t{m.x:F1}\t{m.y:F1}\t{m.f:F1}\t{m.why}")));
        Console.Write(report);
        return 0;
    }

    // Triangle against an axis-aligned box (centre c, half extents e, e, ez), by separating axes: the box's three axes,
    // the triangle's normal, and the nine edge-by-axis cross products (Akenine-Moller).
    static bool TriBox(Tri t, V3 c, double e, double ez)
    {
        V3 a = Sub(t.A, c), b = Sub(t.B, c), d = Sub(t.C, c);
        if (Math.Min(a.X, Math.Min(b.X, d.X)) > e || Math.Max(a.X, Math.Max(b.X, d.X)) < -e) return false;
        if (Math.Min(a.Y, Math.Min(b.Y, d.Y)) > e || Math.Max(a.Y, Math.Max(b.Y, d.Y)) < -e) return false;
        if (Math.Min(a.Z, Math.Min(b.Z, d.Z)) > ez || Math.Max(a.Z, Math.Max(b.Z, d.Z)) < -ez) return false;
        var ext = new V3(e, e, ez);
        bool Separated(V3 axis)
        {
            double pa = Dot(a, axis), pb = Dot(b, axis), pd = Dot(d, axis);
            double rad = ext.X * Math.Abs(axis.X) + ext.Y * Math.Abs(axis.Y) + ext.Z * Math.Abs(axis.Z);
            return Math.Min(pa, Math.Min(pb, pd)) > rad || Math.Max(pa, Math.Max(pb, pd)) < -rad;
        }
        var edges = new[] { Sub(b, a), Sub(d, b), Sub(a, d) };
        if (Separated(Cross(edges[0], edges[1]))) return false;
        var axes = new[] { new V3(1, 0, 0), new V3(0, 1, 0), new V3(0, 0, 1) };
        foreach (var ed in edges)
            foreach (var ax in axes)
            {
                var s = Cross(ed, ax);
                if (Dot(s, s) > 1e-12 && Separated(s)) return false;
            }
        return true;
    }
}
