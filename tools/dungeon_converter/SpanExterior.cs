// Research only (shared map generator proposal, work/notes/20261128-113243-mapgen.md). Opt-in with --span-exterior on a
// --group town conversion; the running game never passes it, so town output is unchanged.
//
// Runs the dungeon span-grid pipeline (BuildGrid .. WriteMap, the same steps building interiors use) on the town's
// collider triangles plus its walkable terrain, under a flat sky cap, and scores the emitted map with the exterior
// metric (CityFidelity.cs ExteriorMetric). The result sits beside the town raster's own score, so the proposal can say
// what the shared generator would gain or lose outdoors, measured, not guessed.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;

static partial class Program
{
    static int? SkyCeiling; // WriteMap gives the ceiling at this height the sky texture (null: never)
    // --exact-terrain: terrain triangles (Instance == TerrainInstance) keep their exact plane even when nearly flat, as
    // the town raster's terrain sectors do, instead of rounding to ZQuant. Off: AssignPlanes is unchanged.
    const int TerrainInstance = -2;
    static bool exactTerrainPlanes;

    static partial class City
    {
        public static void SpanExterior(string[] args, Scene scene, string outDir, string slug, int bx0, int bx1, int by0, int by1, double startX, double startY)
        {
            string Arg(string name, string fallback) { int at = Array.IndexOf(args, name); return at >= 0 ? args[at + 1] : fallback; }
            var clock = Stopwatch.StartNew();
            var marks = new List<string>();
            void Mark(string stage) { marks.Add(FormattableString.Invariant($"{stage} {clock.Elapsed.TotalSeconds:F2}")); }
            tris.Clear();
            for (int n = 0; n < scene.Colliders.Count; n++)
            {
                var (a, b, c) = scene.Colliders[n];
                tris.Add(new Tri { A = a, B = b, C = c, N = scene.ColliderNormals[n], Model = 0, Instance = -1 });
            }
            int modelTris = tris.Count;
            void Add(V3 a, V3 b, V3 c, bool up)
            {
                var n = Cross(Sub(b, a), Sub(c, a));
                double len = Math.Sqrt(Dot(n, n));
                if (len < 1e-9) return;
                if ((n.Z > 0) != up) { (b, c) = (c, b); n = new V3(-n.X, -n.Y, -n.Z); }
                tris.Add(new Tri { A = a, B = b, C = c, N = new V3(n.X / len, n.Y / len, n.Z / len), Instance = up ? TerrainInstance : -1 });
            }
            exactTerrainPlanes = args.Contains("--exact-terrain");
            V3 P(int tx, int ty) => new V3(DoomX(tx), DoomY(ty), DoomZ(tx, ty));
            for (int ty = by0; ty < by1; ty++)
                for (int tx = bx0; tx < bx1; tx++)
                {
                    if (!Walkable(tx, ty)) continue;
                    Add(P(tx, ty), P(tx, ty + 1), P(tx + 1, ty + 1), true);
                    Add(P(tx, ty), P(tx + 1, ty + 1), P(tx + 1, ty), true);
                }
            // The sky cap: one downward face over the whole area, well above the tallest model.
            double top = tris.Max(t => Math.Max(t.A.Z, Math.Max(t.B.Z, t.C.Z)));
            int cap = (int)Math.Ceiling((top + 64) / ZQuant) * ZQuant;
            double X0 = DoomX(bx0), X1 = DoomX(bx1), Y0 = DoomY(by0), Y1 = DoomY(by1);
            Add(new V3(X0, Y0, cap), new V3(X1, Y0, cap), new V3(X1, Y1, cap), false);
            Add(new V3(X0, Y0, cap), new V3(X1, Y1, cap), new V3(X0, Y1, cap), false);
            SkyCeiling = cap;
            Mark("input");
            if (args.Contains("--exact-exterior")) { ExactExterior(args, scene, outDir, slug, bx0, bx1, by0, by1, startX, startY); return; } // ExactExterior.cs

            bool cellSet = args.Contains("--cell");
            if (cellSet) cell = int.Parse(Arg("--cell", "12"));
            ApplyWorldScale(cellSet);
            smoothDungeon = !args.Contains("--plain-angled");
            BuildGrid(); Mark("build-grid");
            ApplyWalls(); ApplyPosts(); Mark("walls-posts");
            RelaxStairs(); CloseGaps(); Mark("stairs-gaps");
            if (!args.Contains("--no-ceiling-relief")) { RelieveCeilings(); Mark("ceiling-relief"); }
            AssignPlanes(); if (smoothDungeon) AbsorbSlivers(); Mark("planes-slivers");
            int si = Math.Clamp((int)Math.Floor((startX - minX) / (double)cell), 0, width - 1), sj = Math.Clamp((int)Math.Floor((startY - minY) / (double)cell), 0, height - 1);
            var startSpans = grid[Index(si, sj)];
            entranceMarker = new V3(startX, startY, startSpans.Count > 0 ? startSpans[0].F + 2 : 0);
            var nodes = BuildNodes(out var edges); Mark("route-nodes");
            int startNode = FindStart(nodes, entranceMarker);
            string dir = Path.Combine(outDir, "span");
            Directory.CreateDirectory(dir);
            string wad = Path.Combine(dir, slug + ".wad");
            var stats = WriteMap(wad, nodes[startNode], WritePoints(nodes, edges, startNode)); Mark("write-map");

            // Column census: how many open spans each cell holds (more than one is a stacked layer: an overhang, arch or
            // bridge with room below), and their area.
            int open = 0, multi = 0, maxSpans = 0;
            long upperTops = 0;
            foreach (var spans in grid)
            {
                if (spans.Count == 0) continue;
                open++;
                if (spans.Count > 1) { multi++; upperTops += spans.Count - 1; }
                maxSpans = Math.Max(maxSpans, spans.Count);
            }
            double cellArea = (double)cell * cell;
            Console.WriteLine(FormattableString.Invariant(
                $"SPANEXT {slug} cell {cell} smooth {smoothDungeon} model-tris {modelTris} all-tris {tris.Count} grid {width}x{height} open-cells {open} stacked-cells {multi} upper-tops-area {upperTops * cellArea / 1e6:F2}M max-spans {maxSpans} sectors {stats.sectors} lines {stats.lines} controls {stats.controls} seconds {clock.Elapsed.TotalSeconds:F2}"));
            Console.WriteLine("SPANEXT stages " + string.Join("; ", marks));
            ExteriorMetric(wad, slug, dir, Arg("--fidelity-cache", null), scene, bx0, bx1, by0, by1, startX, startY);
        }
    }
}
