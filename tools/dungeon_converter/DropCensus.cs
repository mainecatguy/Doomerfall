// Drop census (--drop-census, diagnostic only; work/notes/20261214-104327.md). For every route link that drops off a
// ledge (the lower node more than a step below the upper one), asks Daggerfall's model whether a player body (radius
// 10.5, the game's on Daggerfall maps) standing on the lower node still rests on the ledge: Doom's square body stands
// on the highest floor anywhere under it, so a lower node within a body width of the edge is a spot where the body
// does not fall. Also asks whether walking on past the node in the link's direction (up to 48 units), or then a little
// to either side, lets the body fall, as the QA bot's drop walk does (tools/qa/qa.py drop). Prints one DROPCENSUS line
// (not_straight_on: needs the side step; no_fall_within_48: neither falls); changes nothing in the map.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

static partial class Program
{
    static bool dropCensus;

    static void XDropCensus(string points, string slug)
    {
        const double R = 10.5, Height = 56;
        double step = routeStep;
        var nodes = new Dictionary<int, (double x, double y, double f)>();
        var drops = new List<(int a, int b)>();
        foreach (var line in points.Split('\n'))
        {
            var f = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
            if (f.Length >= 5 && f[0] == "N")
                nodes[int.Parse(f[1])] = (double.Parse(f[2], CultureInfo.InvariantCulture), double.Parse(f[3], CultureInfo.InvariantCulture), double.Parse(f[4], CultureInfo.InvariantCulture));
            else if (f.Length >= 3 && f[0] == "E") drops.Add((int.Parse(f[1]), int.Parse(f[2])));
        }
        drops = drops.Where(e => nodes.ContainsKey(e.a) && nodes.ContainsKey(e.b) && nodes[e.b].f < nodes[e.a].f - step).ToList();

        // The body's footprint, 5 x 5 samples: is any part of it over a floor between the landing and the ledge?
        bool Held(double x, double y, double fa, double fb)
        {
            for (int i = -2; i <= 2; i++)
                for (int j = -2; j <= 2; j++)
                    foreach (var v in XColumn(x + i * R / 2, y + j * R / 2))
                        if (v.Lo > fb + step && v.Lo <= fa + step && v.Hi - v.Lo >= 1) return true;
            return false;
        }
        // The body fits at the ledge's height over its whole footprint (no wall in the way of the walk on).
        bool Fits(double x, double y, double fa)
        {
            for (int i = -2; i <= 2; i++)
                for (int j = -2; j <= 2; j++)
                    if (!XColumn(x + i * R / 2, y + j * R / 2).Any(v => v.Lo <= fa + step && v.Hi >= fa + Height)) return false;
            return true;
        }
        int heldAtNode = 0, noFall = 0, sameSpot = 0, straightOnly = 0;
        var examples = new List<string>();
        // The QA bot's drop walk (tools/qa/qa.py drop): on past the node, then to either side.
        var pushes = new[] { 4, 8, 12, 16, 24, 32, 40, 48 };
        var sides = new[] { 12, -12, 20, -20 };
        var alongs = new[] { 0, 12, 24 };
        foreach (var (a, b) in drops)
        {
            var (ax, ay, fa) = nodes[a];
            var (bx, by, fb) = nodes[b];
            double dx = bx - ax, dy = by - ay, n = Math.Sqrt(dx * dx + dy * dy);
            if (n < 1) { sameSpot++; continue; } // a drop straight down (a hole under the node): not walked off
            if (!Held(bx, by, fa, fb)) continue;
            heldAtNode++;
            bool FallsAt(double along, double side)
            {
                double x = bx + (dx * along - dy * side) / n, y = by + (dy * along + dx * side) / n;
                return !Held(x, y, fa, fb) && Fits(x, y, fa);
            }
            bool falls = pushes.Any(d => FallsAt(d, 0));
            if (!falls)
            {
                straightOnly++;
                falls = sides.Any(s => alongs.Any(d => FallsAt(d, s)));
            }
            if (!falls)
            {
                noFall++;
                if (examples.Count < 5) examples.Add(FormattableString.Invariant($"({ax:0},{ay:0},{fa:0})->({bx:0},{by:0},{fb:0})"));
            }
        }
        Console.WriteLine($"DROPCENSUS {slug} drops {drops.Count} held_at_node {heldAtNode} not_straight_on {straightOnly} no_fall_within_48 {noFall} straight_down {sameSpot}" +
            (examples.Count > 0 ? " e.g. " + string.Join(" ", examples) : ""));
    }
}
