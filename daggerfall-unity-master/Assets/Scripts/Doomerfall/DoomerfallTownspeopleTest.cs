// Doomerfall: test hooks for persistent townspeople. Inactive unless Daggerfall starts with a test flag.
//
//   -dftownreport     logs a census of each town's roster, and every 2 seconds the people listed near the player.
//   -dftownhour <h>   sets the clock once to hour h of the current day, so separate launches share a time.
//
// DoomerfallTownspeople holds one of these only when a flag is given, and calls it after each poll.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using DaggerfallConnect;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    // Test-only views of a roster: no-path walks recorded through TownRoster.OnNoPath, and grid lookups.
    internal static class TownRosterTestViews
    {
        static readonly Dictionary<TownRoster, List<int[]>> noPaths = new Dictionary<TownRoster, List<int[]>>();

        // Each distinct no-path walk as {person, building a, sx, sy, building b, tx, ty}. The first call attaches the hook.
        internal static List<int[]> NoPaths(this TownRoster roster)
        {
            List<int[]> list;
            if (noPaths.TryGetValue(roster, out list))
                return list;
            list = noPaths[roster] = new List<int[]>();
            HashSet<string> seen = new HashSet<string>();
            roster.OnNoPath = (p, s, sx, sy, tx, ty) =>
            {
                if (seen.Add(p.index + ":" + s.start))
                    list.Add(new[] { p.index, roster.Sites[s.a].key, sx, sy, roster.Sites[s.b].key, tx, ty });
            };
            return list;
        }

        internal static bool WalkableAt(this TownRoster roster, double x, double z) { return roster.Walkable(roster.CellX(x), roster.CellY(z)); }
        internal static bool WalkableCell(this TownRoster roster, int cx, int cy) { return roster.Walkable(cx, cy); }
    }

    internal sealed class DoomerfallTownspeopleTest
    {
        readonly bool report;
        double hour = -1;
        float nextReport;
        TownRoster censused;

        DoomerfallTownspeopleTest(bool report, double hour)
        {
            this.report = report;
            this.hour = hour;
        }

        // Null in normal play.
        internal static DoomerfallTownspeopleTest FromCommandLine()
        {
            string[] args = Environment.GetCommandLineArgs();
            bool report = Array.IndexOf(args, "-dftownreport") >= 0;
            double hour = -1;
            int at = Array.IndexOf(args, "-dftownhour");
            if (at >= 0 && at + 1 < args.Length)
                double.TryParse(args[at + 1], NumberStyles.Float, CultureInfo.InvariantCulture, out hour);
            return report || hour >= 0 ? new DoomerfallTownspeopleTest(report, hour) : null;
        }

        // Called once per poll while in game, before anything is listed.
        internal void BeforePoll(DoomerfallBridge bridge)
        {
            if (hour < 0)
                return;
            DaggerfallDateTime now = DaggerfallUnity.Instance.WorldTime.Now;
            now.FromSeconds((now.ToSeconds() / 86400UL) * 86400UL + (ulong)(hour * 3600));
            bridge.LogLine(string.Format("town: test clock set to {0}", now.LongDateTimeString()));
            hour = -1;
        }

        // Called after the people near the player are listed to Doom.
        internal void AfterPublish(DoomerfallBridge bridge, TownRoster roster, List<DoomerfallTownspeople.Candidate> candidates, double hours, double px, double pz, int deadCount)
        {
            if (!report)
                return;
            if (roster != censused)
            {
                censused = roster;
                roster.NoPaths();   // attach the no-path hook before any pose is worked out
                Census(bridge, roster);
                last.Clear();
            }
            this.bridge = bridge;
            Live(roster, candidates, hours);
            if (Time.unscaledTime < nextReport)
                return;
            nextReport = Time.unscaledTime + 2;
            ulong digest = 17;
            foreach (DoomerfallTownspeople.Candidate c in candidates)
                digest = TownRoster.Hash(digest, c.person.id ^ (ulong)(long)Math.Round(c.pose.x) * 31 ^ (ulong)(long)Math.Round(c.pose.z));
            bridge.LogLine(string.Format("town: report hour {0:F3} player {1:F0},{2:F0} visible {3} digest {4:x16} dead {5}", hours % 24, px, pz, candidates.Count, digest, deadCount));
            bridge.LogLine(string.Format("town: live since last report: {0} moves over one cell between polls{1}; {2} shown and {3} hidden by schedule, {4} of them away from every door{5}; no-path walks {6}{7}",
                liveJumps, liveJump, liveShows, liveHides, liveAway, liveAwayAt, roster.NoPaths().Count, ""));
            liveJumps = liveShows = liveHides = liveAway = 0;
            liveJump = liveAwayAt = "";
            for (int i = 0; i < candidates.Count && i < 6; i++)
                bridge.LogLine(string.Format("townrow {0:x16} {1:F1} {2:F1} {3:F2} {4:F2} {5}", candidates[i].person.id, candidates[i].pose.x, candidates[i].pose.z, candidates[i].pose.vx, candidates[i].pose.vz, candidates[i].person.habit));
        }

        // ---- Doors and continuity ----

        const double OneCell = TownRoster.Cell;
        readonly Dictionary<ulong, Vector2> last = new Dictionary<ulong, Vector2>();
        double lastHours = -1, prevHours = -1;
        DoomerfallBridge bridge;
        int liveJumps, liveShows, liveHides, liveAway;
        string liveJump = "", liveAwayAt = "";

        // Poll to poll: a person listed twice moves less than a cell; a person who appears or vanishes while well
        // inside the listed range (so not by range or the row cap) does so at a door. Clock jumps (menus, rest) reset.
        void Live(TownRoster roster, List<DoomerfallTownspeople.Candidate> candidates, double hours)
        {
            bool fresh = lastHours < 0 || hours < lastHours || hours - lastHours > 0.05;
            prevHours = lastHours;
            lastHours = hours;
            double edge = candidates.Count >= 128 ? candidates[candidates.Count - 1].distance - 400 : 5600;
            Dictionary<ulong, Vector2> now = new Dictionary<ulong, Vector2>();
            foreach (DoomerfallTownspeople.Candidate c in candidates)
            {
                Vector2 at = new Vector2((float)c.pose.x, (float)c.pose.z);
                now[c.person.id] = at;
                if (fresh || c.distance > edge)
                    continue;
                Vector2 before;
                if (last.TryGetValue(c.person.id, out before))
                {
                    if ((at - before).magnitude > OneCell)
                    {
                        liveJumps++;
                        liveJump = string.Format(" (last {0:x16} {1:F0},{2:F0} to {3:F0},{4:F0})", c.person.id, before.x, before.y, at.x, at.y);
                    }
                }
                else
                {
                    liveShows++;
                    NoteDoor(roster, c.person, at, "show", hours);
                }
            }
            if (!fresh)
                foreach (KeyValuePair<ulong, Vector2> kv in last)
                {
                    if (now.ContainsKey(kv.Key))
                        continue;
                    TownPerson p = null;
                    foreach (TownPerson q in roster.People)
                        if (q.id == kv.Key) { p = q; break; }
                    TownRoster.Step step;
                    // Still out on the schedule: it left the list by range or the cap, not through a door.
                    if (p == null || (roster.FindStep(p, hours, out step) && step.kind != 0 && roster.Pose(p, step, hours).visible))
                        continue;
                    liveHides++;
                    NoteDoor(roster, p, kv.Value, "hide", hours);
                }
            last.Clear();
            foreach (KeyValuePair<ulong, Vector2> kv in now)
                last[kv.Key] = kv.Value;
        }

        void NoteDoor(TownRoster roster, TownPerson p, Vector2 at, string what, double hours)
        {
            double nearest = double.MaxValue;
            for (int s = 0; s < roster.Sites.Count; s++)
                nearest = Math.Min(nearest, (roster.DoorPoint(s) - at).magnitude);
            if (nearest <= OneCell)
                return;
            liveAway++;
            liveAwayAt = string.Format(" (last {0:x16} at {1:F0},{2:F0})", p.id, at.x, at.y);
            TownRoster.Step now, before;
            bool hasNow = roster.FindStep(p, hours, out now), hasBefore = roster.FindStep(p, prevHours, out before);
            bool noPath = false;
            foreach (int[] w in roster.NoPaths())
                noPath |= w[0] == p.index;
            bridge.LogLine(string.Format("town: off-door {0} person {1} {2:x16} {3} at {4:F0},{5:F0} ({6:F0} from nearest door point) hour {7:F4} prev poll {8:F4}; previous step {9}; current step {10}; person has a no-path walk: {11}",
                what, p.index, p.id, p.habit, at.x, at.y, nearest, hours % 24, prevHours % 24, Describe(roster, p, before, hasBefore, prevHours), Describe(roster, p, now, hasNow, hours), noPath));
        }

        static string Describe(TownRoster roster, TownPerson p, TownRoster.Step s, bool found, double hours)
        {
            if (!found)
                return "none";
            TownPose pose = roster.Pose(p, s, hours);
            return string.Format("kind {0} building {1}->{2} ends {3} {4:F4}-{5:F4}h (in {6}) pose {7} {8:F0},{9:F0}",
                s.kind, roster.Sites[s.a].key, roster.Sites[s.b].key, s.ends, s.start % 24, s.end % 24, p.plan.Contains(s) ? "plan" : p.planBefore.Contains(s) ? "planBefore" : "neither", pose.visible ? "visible" : "hidden", pose.x, pose.z);
        }

        // Every step boundary of every person over two days, straight from the schedule: the pose just before and just
        // after must be within a cell, and every hide or show must be within a cell of that building's door point.
        static void Sweep(DoomerfallBridge bridge, TownRoster roster, int day)
        {
            int doors = 0, outsideDoors = 0, ahead = 0, behind = 0;
            for (int s = 0; s < roster.Sites.Count; s++)
                if (roster.Sites[s].door)
                {
                    doors++;
                    Vector2 d = roster.DoorPoint(s), n = new Vector2(roster.Sites[s].doorNX, roster.Sites[s].doorNZ);
                    if (roster.WalkableAt(d.x, d.y))
                        outsideDoors++;
                    // Which side of the door is street: along the normal (out) or against it (in).
                    if (roster.WalkableAt(d.x + n.x * 72, d.y + n.y * 72)) ahead++;
                    if (roster.WalkableAt(d.x - n.x * 120, d.y - n.y * 120)) behind++;
                }
            bridge.LogLine(string.Format("town: doors: {0} of {1} places have a street door; {2} of those door points are on walkable ground; walkable a cell out along the normal {3}, two cells in against it {4}",
                doors, roster.Sites.Count, outsideDoors, ahead, behind));
            int boundaries = 0, jumps = 0, shows = 0, hides = 0, badShows = 0, badHides = 0, noDoor = 0;
            double worstJump = 0, worstDoor = 0, fastest = 0;
            string jumpAt = "", doorAt = "", fastAt = "";
            foreach (TownPerson p in roster.People)
            {
                TownRoster.Step ignored;
                for (int d = 0; d < 2; d++)
                {
                    roster.FindStep(p, (day + d) * 24 + 12, out ignored);
                    List<TownRoster.Step> plan = p.plan;
                    TownPose before = new TownPose();
                    TownRoster.Step prev = default(TownRoster.Step);
                    double prevEnd = double.MinValue;
                    for (int i = 0; i <= plan.Count; i++)
                    {
                        TownPose start = new TownPose();
                        TownRoster.Step s = i < plan.Count ? plan[i] : default(TownRoster.Step);
                        if (i < plan.Count)
                        {
                            if (s.kind == 2)
                            {
                                TownPose mid = roster.Pose(p, s, (s.start + s.end) / 2);
                                double speed = Math.Sqrt(mid.vx * mid.vx + mid.vz * mid.vz);
                                if (speed > fastest) { fastest = speed; fastAt = string.Format("{0} {1}->{2} ends {3}", p.index, roster.Sites[s.a].key, roster.Sites[s.b].key, s.ends); }
                            }
                            start = roster.Pose(p, s, s.start + 1e-7);
                        }
                        bool joined = i > 0 && i < plan.Count && Math.Abs(s.start - prevEnd) < 1e-6;
                        boundaries++;
                        if (joined && before.visible && start.visible)
                        {
                            double jump = Math.Sqrt((start.x - before.x) * (start.x - before.x) + (start.z - before.z) * (start.z - before.z));
                            if (jump > OneCell) jumps++;
                            if (jump > worstJump) { worstJump = jump; jumpAt = string.Format("{0} at {1:F3}h kinds {2}->{3}", p.index, s.start % 24, prev.kind, s.kind); }
                        }
                        else
                        {
                            if (before.visible)
                            {
                                hides++;
                                double miss = DoorMiss(roster, prev.b, before, ref noDoor);
                                if (miss > OneCell) badHides++;
                                if (miss > worstDoor) { worstDoor = miss; doorAt = string.Format("{0} hides at {1:F3}h by building {2}", p.index, prevEnd % 24, roster.Sites[prev.b].key); }
                            }
                            if (start.visible)
                            {
                                shows++;
                                double miss = DoorMiss(roster, s.a, start, ref noDoor);
                                if (miss > OneCell) badShows++;
                                if (miss > worstDoor) { worstDoor = miss; doorAt = string.Format("{0} shows at {1:F3}h by building {2}", p.index, s.start % 24, roster.Sites[s.a].key); }
                            }
                        }
                        if (i < plan.Count)
                        {
                            before = roster.Pose(p, s, s.end - 1e-7);
                            prev = s;
                            prevEnd = s.end;
                        }
                    }
                }
            }
            bridge.LogLine(string.Format("town: sweep over 2 days: {0} step boundaries, {1} jumps over a cell (worst {2:F0}: {3}); {4} shows and {5} hides, {6} and {7} more than a cell from the door point (worst {8:F0}: {9}); {10} at places with no street door; fastest walk {11:F1} units/game s ({12}); no-path walks {13}{14}",
                boundaries, jumps, worstJump, jumpAt, shows, hides, badShows, badHides, worstDoor, doorAt, noDoor, fastest, fastAt, roster.NoPaths().Count, ""));
            NoPaths(bridge, roster);
            Places(bridge, roster);
        }

        // Each person's own places: how many differ, by habit, and how many homes, workplaces or stops have no street door.
        static void Places(DoomerfallBridge bridge, TownRoster roster)
        {
            int[] people = new int[6], full = new int[6], minimum = { 9, 9, 9, 9, 9, 9 };
            int doorless = 0;
            string doorlessAt = "";
            foreach (TownPerson p in roster.People)
            {
                int h = (int)p.habit, distinct = new HashSet<int>(p.haunts).Count;
                people[h]++;
                if (distinct == p.haunts.Length) full[h]++;
                minimum[h] = Math.Min(minimum[h], distinct);
                List<int> own = new List<int>(p.haunts) { p.home };
                foreach (int s in own)
                    if (!roster.Sites[s].door)
                    {
                        doorless++;
                        doorlessAt = string.Format(" (last person {0} {1} building {2} {3})", p.index, p.habit, roster.Sites[s].key, roster.Sites[s].type);
                    }
            }
            StringBuilder line = new StringBuilder();
            for (int h = 0; h < 6; h++)
                if (people[h] > 0)
                    line.AppendFormat(" {0} {1}/{2} (fewest {3})", (TownPerson.Habit)h, full[h], people[h], minimum[h]);
            int doorSites = 0;
            foreach (TownRoster.Site s in roster.Sites)
                if (s.door) doorSites++;
            bridge.LogLine(string.Format("town: places: all own places different:{0}; homes, workplaces and stops with no street door {1}{2}; {3} of {4} places have a street door",
                line, doorless, doorlessAt, doorSites, roster.Sites.Count));
        }

        // Each no-path walk with why: the walkable area (8-connected, as the path search) around each end cell. Ends in
        // different areas cannot be joined by any street path; ends in one area failed only by the search limit.
        static void NoPaths(DoomerfallBridge bridge, TownRoster roster)
        {
            int[] area = new int[roster.GridW * roster.GridH];
            List<int> sizes = new List<int> { 0 };
            Dictionary<string, int> pairs = new Dictionary<string, int>();
            foreach (int[] w in roster.NoPaths())
            {
                int a = Area(roster, area, sizes, w[2], w[3]), b = Area(roster, area, sizes, w[5], w[6]);
                string key = string.Format("building {0} cell {1},{2} (area {3}, {4} cells) to building {5} cell {6},{7} (area {8}, {9} cells): {10}",
                    w[1], w[2], w[3], a, a > 0 ? sizes[a] : 0, w[4], w[5], w[6], b, b > 0 ? sizes[b] : 0, a == 0 || b == 0 ? "an end is not walkable" : a != b ? "separate walkable areas" : "one area, search limit");
                int n;
                pairs.TryGetValue(key, out n);
                pairs[key] = n + 1;
            }
            int largest = 0;
            for (int i = 1; i < sizes.Count; i++)
                if (sizes[i] > sizes[largest]) largest = i;
            bridge.LogLine(string.Format("town: no path: {0} walks over {1} distinct ends; largest walkable area so far {2} cells", roster.NoPaths().Count, pairs.Count, sizes[largest]));
            foreach (KeyValuePair<string, int> kv in pairs)
                bridge.LogLine(string.Format("town: no path x{0}: {1}", kv.Value, kv.Key));
        }

        static int Area(TownRoster roster, int[] area, List<int> sizes, int cx, int cy)
        {
            if (!roster.WalkableCell(cx, cy))
                return 0;
            int start = cy * roster.GridW + cx;
            if (area[start] != 0)
                return area[start];
            int id = sizes.Count, count = 0;
            Stack<int> open = new Stack<int>();
            open.Push(start);
            area[start] = id;
            while (open.Count > 0)
            {
                int cur = open.Pop(), x = cur % roster.GridW, y = cur / roster.GridW;
                count++;
                for (int dy = -1; dy <= 1; dy++)
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        int nx = x + dx, ny = y + dy;
                        if ((dx == 0 && dy == 0) || !roster.WalkableCell(nx, ny) || (dx != 0 && dy != 0 && (!roster.WalkableCell(nx, y) || !roster.WalkableCell(x, ny))))
                            continue;
                        int n = ny * roster.GridW + nx;
                        if (area[n] != 0)
                            continue;
                        area[n] = id;
                        open.Push(n);
                    }
            }
            sizes.Add(count);
            return id;
        }

        static double DoorMiss(TownRoster roster, int site, TownPose pose, ref int noDoor)
        {
            if (!roster.Sites[site].door)
                noDoor++;
            Vector2 d = roster.DoorPoint(site);
            return Math.Sqrt((pose.x - d.x) * (pose.x - d.x) + (pose.z - d.y) * (pose.z - d.y));
        }

        // Who is out of doors at each hour, by habit, for comparing with Daggerfall's streets (people 6:00-18:00 only).
        static void OutByHour(DoomerfallBridge bridge, TownRoster roster, int day)
        {
            StringBuilder line = new StringBuilder();
            foreach (int h in new[] { 0, 3, 6, 7, 8, 10, 12, 15, 17, 18, 19, 20, 21, 22, 23 })
            {
                int[] byHabit = new int[6];
                int outside = 0;
                foreach (TownPerson p in roster.People)
                {
                    TownRoster.Step step;
                    if (roster.FindStep(p, (day + 1) * 24 + h, out step) && step.kind != 0)
                    {
                        outside++;
                        byHabit[(int)p.habit]++;
                    }
                }
                line.AppendFormat(" {0:D2}h:{1}(W{2} H{3} R{4} N{5} P{6} G{7})", h, outside, byHabit[0], byHabit[1], byHabit[2], byHabit[3], byHabit[4], byHabit[5]);
            }
            int[] count = new int[6];
            foreach (TownPerson p in roster.People)
                count[(int)p.habit]++;
            bridge.LogLine(string.Format("town: habits W{0} H{1} R{2} N{3} P{4} G{5}; out of doors by hour:{6}", count[0], count[1], count[2], count[3], count[4], count[5], line));
        }

        // Who lives here and where they spend their days. Independent of the live clock, so launches can be compared.
        static void Census(DoomerfallBridge bridge, TownRoster roster)
        {
            StringBuilder all = new StringBuilder();
            foreach (TownPerson p in roster.People)
                all.AppendFormat("{0:x16}{1}{2}{3}{4:F3}{5:F3};", p.id, p.archive, p.home, p.habit, p.wake, p.sleep);
            bridge.LogLine(string.Format("town: census {0} people, digest {1:x16}", roster.People.Length, TownRoster.Hash(Fnv(all.ToString()), 1)));
            int day = (int)(DaggerfallUnity.Instance.WorldTime.Now.ToSeconds() / 86400UL);
            int shown = 0, near = 0, samples = 0;
            for (int i = 0; i < roster.People.Length && i < 40; i++)
            {
                TownPerson p = roster.People[i];
                int seen = 0, close = 0;
                // Seven days at four daytime hours: how often the person is at one of their own places.
                for (int d = 0; d < 7; d++)
                    foreach (double h in new[] { 9.0, 12.0, 15.0, 18.0 })
                    {
                        TownRoster.Step step;
                        if (!roster.FindStep(p, (day + d) * 24 + h, out step))
                            continue;
                        seen++;
                        if (step.kind != 2)
                            close++;
                    }
                near += close;
                samples += seen;
                if (shown++ < 12)
                    bridge.LogLine(string.Format("town: person {0} {1:x16} {2} archive {3} {4}, home {5} ({6}), haunts {7}, awake {8:F1}-{9:F1}, at own places {10}/{11}",
                        p.index, p.id, p.Name, p.archive, p.habit, roster.Sites[p.home].key, roster.Sites[p.home].type,
                        string.Join(",", Array.ConvertAll(p.haunts, s => roster.Sites[s].type.ToString())), p.wake, p.sleep, close, seen));
            }
            bridge.LogLine(string.Format("town: first 40 people were at one of their own places in {0} of {1} daytime samples", near, samples));
            HomeOrdinals(bridge, roster);
            OutByHour(bridge, roster, day);
            System.Diagnostics.Stopwatch clock = System.Diagnostics.Stopwatch.StartNew();
            Sweep(bridge, roster, day);
            bridge.LogLine(string.Format("town: sweep took {0} ms", clock.ElapsedMilliseconds));
            // The largest city too, without going there: its path searches are the worst case.
            DFLocation city;
            if (!sweptCity && DaggerfallUnity.Instance.ContentReader.GetLocation("Daggerfall", "Daggerfall", out city))
            {
                sweptCity = true;
                clock.Reset();
                clock.Start();
                TownRoster big = new TownRoster(city, Entity.Races.Breton);
                bridge.LogLine(string.Format("town: Daggerfall city for the sweep: {0} people, {1} places, built in {2} ms", big.People.Length, big.Sites.Count, clock.ElapsedMilliseconds));
                clock.Reset();
                clock.Start();
                big.NoPaths();
                Sweep(bridge, big, day);
                bridge.LogLine(string.Format("town: Daggerfall city sweep took {0} ms", clock.ElapsedMilliseconds));
            }
        }

        static bool sweptCity;

        // Each lived-in home as "townhome ordinal key residents". The ordinal counts building records block by block,
        // rows then columns, as the converter's --list-buildings does, so a harness can find the home's door.
        static void HomeOrdinals(DoomerfallBridge bridge, TownRoster roster)
        {
            DFLocation location = GameManager.Instance.PlayerGPS.CurrentLocation;
            DFBlock[] blocks = RMBLayout.GetLocationBuildingData(location);
            int width = location.Exterior.ExteriorData.Width, height = location.Exterior.ExteriorData.Height;
            Dictionary<int, int> residents = new Dictionary<int, int>();
            foreach (TownPerson p in roster.People)
            {
                int key = roster.Sites[p.home].key, n;
                residents.TryGetValue(key, out n);
                residents[key] = n + 1;
            }
            int ordinal = 0;
            for (int y = 0; y < height; y++)
                for (int x = 0; x < width; x++)
                {
                    int records = blocks[y * width + x].RmbBlock.SubRecords.Length;
                    for (int r = 0; r < records; r++, ordinal++)
                    {
                        int key = BuildingDirectory.MakeBuildingKey((byte)x, (byte)y, (byte)r), n;
                        if (residents.TryGetValue(key, out n))
                            bridge.LogLine(string.Format("townhome {0} {1} {2}", ordinal, key, n));
                    }
                }
        }

        static ulong Fnv(string s)
        {
            ulong h = 14695981039346656037UL;
            foreach (char c in s)
            {
                h ^= c;
                h *= 1099511628211UL;
            }
            return h;
        }
    }
}
