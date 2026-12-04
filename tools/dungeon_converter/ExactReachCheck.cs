// Independent check of the exterior reach flood (test only, --exact-reach-check <dir> beside --exact-exterior).
// ExactExterior.cs makes every layer its reach flood never reached solid. That flood works on the converter's own layer
// graph, so the parity test cannot confirm it. This check floods Daggerfall's capsule body on the raw model faces
// instead (FloodDf, Parity.cs: the same walk as DungeonCaptureTest in Unity, which matched the real Unity flood on
// Privateer's Hold), from the start and from the top surface of every 64-unit column (levitation onto roofs, separate
// sites of one group). Every standing position it reaches must sit on a layer the converter kept: a position on a layer
// the converter made solid is reachable space turned into an invisible wall. The walk is a lower bound on what a player
// reaches (no levitation into side openings, no jumping, no crouching), so a clean result says the converter solidified
// nothing that this walk reaches, not that every solid layer is unreachable.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;

static partial class Program
{
    // Daggerfall's capsule flood on the raw faces from the start and every column top (see the file comment).
    static (Dictionary<(int, int, int), (V3 at, int seed)> flood, int seeds, bool levitate) ExteriorCapsuleFlood(string[] args, double startX, double startY)
    {
        IndexTris(tris);
        double top = SkyCeiling.HasValue ? SkyCeiling.Value - 10 : tris.Max(t => Math.Max(t.A.Z, Math.Max(t.B.Z, t.C.Z))) + 1;
        double x0 = tris.Min(t => Math.Min(t.A.X, Math.Min(t.B.X, t.C.X))), x1 = tris.Max(t => Math.Max(t.A.X, Math.Max(t.B.X, t.C.X)));
        double y0 = tris.Min(t => Math.Min(t.A.Y, Math.Min(t.B.Y, t.C.Y))), y1 = tris.Max(t => Math.Max(t.A.Y, Math.Max(t.B.Y, t.C.Y)));
        // FloodDf probes at most ProbeRange down from a seed; steep terrain lies further below the sky cap than that.
        double bottom = tris.Min(t => Math.Min(t.A.Z, Math.Min(t.B.Z, t.C.Z)));
        V3? TopFloor(double x, double y)
        {
            for (double z = top; z > bottom - ProbeRange; z -= ProbeRange - 16)
                if (FloorBelow(new V3(x, y, z), out var floor)) return new V3(x, y, floor.Z - 6); // FloodDf casts from seed z + 8
            return null;
        }
        var seeds = new List<V3>();
        if (TopFloor(startX, startY) is V3 s0) seeds.Add(s0); else Console.WriteLine("exterior reach check: no floor under the start");
        bool levitate = !args.Contains("--reach-check-walk-only");
        if (levitate)
            for (double y = y0 + 32; y < y1; y += 64)
                for (double x = x0 + 32; x < x1; x += 64)
                    if (TopFloor(x, y) is V3 s) seeds.Add(s);
        return (FloodDf(seeds, PlayerScale.Height), seeds.Count, levitate);
    }

    // --parity-reach: exterior parity samples only positions within a cell of the capsule flood (instead of the converter's
    // own reach verdict), so invisible walls count only where Daggerfall's player can walk or land.
    static Func<double, double, double, bool> CapsuleReachFilter(string[] args, double startX, double startY)
    {
        var near = new Dictionary<(int, int), List<double>>();
        foreach (var (at, _) in ExteriorCapsuleFlood(args, startX, startY).flood.Values)
        {
            var key = ((int)Math.Floor(at.X / ParityCell), (int)Math.Floor(at.Y / ParityCell));
            if (!near.TryGetValue(key, out var l)) near[key] = l = new();
            l.Add(at.Z);
        }
        return (x, y, f) =>
        {
            int i = (int)Math.Floor(x / ParityCell), j = (int)Math.Floor(y / ParityCell);
            for (int di = -1; di <= 1; di++)
                for (int dj = -1; dj <= 1; dj++)
                    if (near.TryGetValue((i + di, j + dj), out var zs) && zs.Any(z => Math.Abs(z - f) <= PlayerScale.Step)) return true;
            return false;
        };
    }

    static void ExactReachCheck(string[] args, string dir, double startX, double startY)
    {
        Directory.CreateDirectory(dir);
        var clock = System.Diagnostics.Stopwatch.StartNew();
        var (flood, seedCount, levitate) = ExteriorCapsuleFlood(args, startX, startY);
        double seconds = clock.Elapsed.TotalSeconds;
        int ok = 0, fromStart = 0;
        var counts = new Dictionary<int, int>();
        var bad = new List<(V3 at, int seed, int state)>();
        foreach (var (at, seed) in flood.Values)
        {
            if (seed == 0) fromStart++;
            int state = xReachState(at.X, at.Y, at.Z);
            counts[state] = counts.GetValueOrDefault(state) + 1;
            if (state == 1) ok++;
            else bad.Add((at, seed, state));
        }
        string Kind(int s) => s switch { 0 => "on a layer made solid", -1 => "in no face", _ => "no layer with that floor" };
        var report = new StringBuilder();
        report.AppendLine(FormattableString.Invariant($"exterior reach check: Daggerfall capsule flood (cell {ParityCell}, body height {PlayerScale.Height:F0}, radius {PlayerScale.Radius:F1}) from the start{(levitate ? $" and {seedCount - 1} column tops" : " only (--reach-check-walk-only)")}, {seconds:F1} s"));
        report.AppendLine($"  positions reached {flood.Count} ({fromStart} walking from the start)");
        report.AppendLine($"  on a layer the converter's flood reached: {ok}");
        report.AppendLine($"  on a layer the converter made solid (reachable space turned solid): {counts.GetValueOrDefault(0)}");
        report.AppendLine($"  in no face: {counts.GetValueOrDefault(-1)}; no layer with that floor (within 1.5): {counts.GetValueOrDefault(-2)}");
        foreach (var g in bad.GroupBy(b => b.state))
        {
            var cubes = g.GroupBy(b => ((int)Math.Floor(b.at.X / 64), (int)Math.Floor(b.at.Y / 64), (int)Math.Floor(b.at.Z / 64))).OrderByDescending(c => c.Count()).ToList();
            report.AppendLine($"  {Kind(g.Key)}: {cubes.Count} places (64-unit cubes), largest first:");
            foreach (var c in cubes.Take(25))
            {
                var m = c.First();
                string column = string.Join(", ", XColumn(m.at.X, m.at.Y).Select(v => FormattableString.Invariant($"{v.Lo:F0}..{v.Hi:F0}")));
                report.AppendLine(FormattableString.Invariant($"    {m.at.X:F0},{m.at.Y:F0} floor {m.at.Z:F0}: {c.Count()} positions ({(c.Any(b => b.seed == 0) ? "walking from the start" : "from a column top")}; converter air {column})"));
            }
        }
        File.WriteAllText(Path.Combine(dir, "reach_check.txt"), report.ToString());
        File.WriteAllLines(Path.Combine(dir, "reach_check_positions.txt"),
            bad.Select(b => FormattableString.Invariant($"{Kind(b.state)}\t{b.at.X:F1}\t{b.at.Y:F1}\t{b.at.Z:F1}\t{(b.seed == 0 ? "start" : "top")}")));
        Console.Write(report);
    }
}
