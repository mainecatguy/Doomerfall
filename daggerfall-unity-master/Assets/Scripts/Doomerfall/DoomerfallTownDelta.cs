// Project:         Doomerfall
// Description:     Decides what townspeople traffic Doom needs, and counts it.

using System.Collections.Generic;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    // Doom keeps the last list and walks each person along the listed velocity (dd_townsfolk.cpp Target), so a row that
    // says what Doom already predicts adds nothing. Each poll this compares every person with the row Doom has:
    //   nobody differs         send nothing
    //   a few differ           send an update list (DFB_TOWNSFOLK_UPDATE): only the changed rows, and a gone row for
    //                          anyone who left; Doom keeps everyone else as it has them
    //   many differ, or the list is due   send the whole list
    // A person differs when the look (archive, flags, facing, height) or the velocity changed, or Doom's walk is more
    // than Tolerance from where Daggerfall has them (a person turning a corner, stopping, or starting). The whole list goes
    // anyway every RefreshSeconds, and at once when Doom asks (OnRequest, which a load or a door sends), a menu closes, a
    // corpse changes, or a Doom loading hold ends. Tolerance is far below a person's size, and Doom eases to each
    // listed position anyway. Interior lists never move, so they are sent whole or not at all.
    internal sealed class DoomerfallTownDelta
    {
        internal enum Plan { Skip, Update, Full }

        internal struct Row
        {
            public ulong id;
            public ushort archive, flags;
            public float x, y, z, vx, vy, facing;
        }

        struct Known
        {
            public Row row;
            public float time;
        }

        const double Tolerance = 60;
        const float RefreshSeconds = 10f;
        const float ReportSeconds = 30f;

        readonly Dictionary<ulong, Known> known = new Dictionary<ulong, Known>();
        readonly HashSet<ulong> listed = new HashSet<ulong>();
        readonly List<string> lastCorpses = new List<string>();
        bool have, lastIndoors;
        int lastMap;
        float lastFull, reportAt;
        int fulls, updates, skipped, events;
        int whyForced, whyCorpse, whyRefresh, whyMany;

        internal bool Force { get; set; }

        // How many people Doom has been told of.
        internal int Count { get { return known.Count; } }

        // changed and gone are filled for Plan.Update: the rows to send, and the people who left.
        internal Plan Decide(List<Row> rows, List<string> corpses, int map, bool indoors, float now, List<Row> changed, List<ulong> gone)
        {
            changed.Clear();
            gone.Clear();
            if (!have || map != lastMap || indoors != lastIndoors || Force) { whyForced++; return Plan.Full; }
            if (now - lastFull >= RefreshSeconds) { whyRefresh++; return Plan.Full; }
            if (!SameCorpses(corpses)) { whyCorpse++; return Plan.Full; }
            listed.Clear();
            foreach (Row r in rows)
            {
                listed.Add(r.id);
                Known k;
                if (!known.TryGetValue(r.id, out k) || Differs(k, r, now))
                    changed.Add(r);
            }
            foreach (ulong id in known.Keys)
                if (!listed.Contains(id))
                    gone.Add(id);
            if (changed.Count + gone.Count == 0)
            {
                skipped++;
                return Plan.Skip;
            }
            if (indoors || (changed.Count + gone.Count) * 2 > rows.Count + 2) { whyMany++; return Plan.Full; }
            return Plan.Update;
        }

        static bool Differs(Known k, Row r, float now)
        {
            Row b = k.row;
            if (r.archive != b.archive || r.flags != b.flags || r.facing != b.facing || r.z != b.z || r.vx != b.vx || r.vy != b.vy)
                return true;
            double dt = now - k.time, ex = b.x + b.vx * dt - r.x, ey = b.y + b.vy * dt - r.y;
            return ex * ex + ey * ey > Tolerance * Tolerance;
        }

        bool SameCorpses(List<string> corpses)
        {
            if (corpses.Count != lastCorpses.Count)
                return false;
            for (int i = 0; i < corpses.Count; i++)
                if (corpses[i] != lastCorpses[i])
                    return false;
            return true;
        }

        // The whole list was sent.
        internal void SentFull(List<Row> rows, List<string> corpses, int map, bool indoors, float now)
        {
            known.Clear();
            foreach (Row r in rows)
                known[r.id] = new Known { row = r, time = now };
            lastCorpses.Clear();
            lastCorpses.AddRange(corpses);
            have = true;
            Force = false;
            lastMap = map;
            lastIndoors = indoors;
            lastFull = now;
            fulls++;
            events += rows.Count + corpses.Count + 2;
        }

        // An update list was sent.
        internal void SentUpdate(List<Row> changed, List<ulong> gone, float now)
        {
            foreach (Row r in changed)
                known[r.id] = new Known { row = r, time = now };
            foreach (ulong id in gone)
                known.Remove(id);
            updates++;
            events += changed.Count + gone.Count + 2;
        }

        // An empty list went out, or the list was dropped: the next list is a whole one.
        internal void Reset() { have = false; }

        // A line for the bridge log every ReportSeconds, or null.
        internal string Report(float now)
        {
            if (now < reportAt)
                return null;
            string line = string.Format("town traffic: {0} events sent in the last {1:0} s: {2} whole lists (forced {3}, refresh {4}, corpse {5}, many changed {6}), {7} update lists, {8} polls with nothing to send; Doom is told of {9} people",
                events, ReportSeconds, fulls, whyForced, whyRefresh, whyCorpse, whyMany, updates, skipped, known.Count);
            reportAt = now + ReportSeconds;
            fulls = updates = skipped = events = whyForced = whyCorpse = whyRefresh = whyMany = 0;
            return line;
        }
    }
}
