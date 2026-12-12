// Doomerfall: the loot containers of an indoor space, found once and kept, for the item and pile polls
// (DoomerfallItems, DoomerfallPiles). Each used to search the whole space's hierarchy four times a second and allocate a
// list each time, so the cost grew with the size of the dungeon.
//
// The set only changes when a loot container is created (a monster drop, a dropped pile, a restored pile, a block
// loading), and every DaggerfallLoot registers itself when it wakes. ActiveGameObjectDatabase.LootRegistrations counts
// those, so the search repeats only when the count or the space changes. A container that is destroyed stays in the
// list as a null entry; callers skip it. A container Daggerfall's culling parks outside the space stays listed.
//
// Culling is the only thing that moves a pile out of the space (CulledGameObjectManager.CullObject), and it records the
// pile's old parent in the same call, so a search never sees a pile that is in neither place. A pile found once stays
// in the list whatever its parent, so culling after the search cannot lose it.

using System;
using System.Collections.Generic;
using System.Diagnostics;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallLootIndex
    {
        const float ReportSeconds = 10f;

        // Test only: search on every poll, as the code did before this index, to measure the difference.
        static readonly bool searchEveryPoll = Array.IndexOf(Environment.GetCommandLineArgs(), "-dflootindexoff") >= 0;

        static readonly List<DaggerfallLoot> cache = new List<DaggerfallLoot>();
        static readonly Stopwatch searchTime = new Stopwatch();
        static int cachedSpace, cachedChildren;
        static int cachedRegistrations = -1;
        static int polls, searches, visited;
        static float reportAt;

        /// <summary>The loot of space, culled loot included. Shared and read-only; entries can be null once destroyed.</summary>
        internal static List<DaggerfallLoot> Get(Transform space)
        {
            polls++;
            // The space's own child count catches a pile moved directly under it without a new registration.
            if (searchEveryPoll || space.GetInstanceID() != cachedSpace || ActiveGameObjectDatabase.LootRegistrations != cachedRegistrations || space.childCount != cachedChildren)
            {
                searchTime.Start();
                cachedSpace = space.GetInstanceID();
                cachedChildren = space.childCount;
                cachedRegistrations = ActiveGameObjectDatabase.LootRegistrations;
                space.GetComponentsInChildren(true, cache);
                DoomerfallCulledLoot.AddCulled(space, cache);   // far piles Daggerfall's culling moved out of the space
                searchTime.Stop();
                searches++;
                visited += cache.Count;
            }
            return cache;
        }

        /// <summary>Every ten seconds, a line for the bridge log: how often the polls asked, how often the hierarchy was really searched and how long the searches took. Otherwise null.</summary>
        internal static string TakeReport()
        {
            if (Time.unscaledTime < reportAt)
                return null;
            string line = reportAt > 0f ? string.Format("lootindex: last {0:0}s: {1} polls, {2} hierarchy searches, {3} loot containers found by them, {4} listed now, {5:0.000} ms searching{6}",
                ReportSeconds, polls, searches, visited, cache.Count, searchTime.Elapsed.TotalMilliseconds, searchEveryPoll ? " (-dflootindexoff)" : "") : null;
            polls = searches = visited = 0;
            searchTime.Reset();
            reportAt = Time.unscaledTime + ReportSeconds;
            return line;
        }
    }
}
