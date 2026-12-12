// Doomerfall: the loot containers of an indoor space, found once and kept, for the item and pile polls
// (DoomerfallItems, DoomerfallPiles). Each used to search the whole space's hierarchy four times a second and allocate a
// list each time, so the cost grew with the size of the dungeon.
//
// The set only changes when a loot container is created (a monster drop, a dropped pile, a restored pile, a block
// loading), and every DaggerfallLoot registers itself when it wakes. ActiveGameObjectDatabase.LootRegistrations counts
// those, so the search repeats only when the count or the space changes. A container that is destroyed stays in the
// list as a null entry; callers skip it. A container Daggerfall's culling parks outside the space stays listed.

using System.Collections.Generic;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallLootIndex
    {
        const float ReportSeconds = 10f;

        static readonly List<DaggerfallLoot> cache = new List<DaggerfallLoot>();
        static int cachedSpace, cachedChildren;
        static int cachedRegistrations = -1;
        static int polls, searches, visited;
        static float reportAt;

        /// <summary>The loot of space, culled loot included. Shared and read-only; entries can be null once destroyed.</summary>
        internal static List<DaggerfallLoot> Get(Transform space)
        {
            polls++;
            // The space's own child count catches a pile moved directly under it without a new registration.
            if (space.GetInstanceID() != cachedSpace || ActiveGameObjectDatabase.LootRegistrations != cachedRegistrations || space.childCount != cachedChildren)
            {
                cachedSpace = space.GetInstanceID();
                cachedChildren = space.childCount;
                cachedRegistrations = ActiveGameObjectDatabase.LootRegistrations;
                space.GetComponentsInChildren(true, cache);
                DoomerfallCulledLoot.AddCulled(space, cache);   // far piles Daggerfall's culling moved out of the space
                searches++;
                visited += cache.Count;
            }
            return cache;
        }

        /// <summary>Every ten seconds, a line for the bridge log: how often the polls asked and how often the hierarchy was really searched. Otherwise null.</summary>
        internal static string TakeReport()
        {
            if (Time.unscaledTime < reportAt)
                return null;
            string line = reportAt > 0f ? string.Format("lootindex: last {0:0}s: {1} polls, {2} hierarchy searches, {3} loot containers found by them, {4} listed now",
                ReportSeconds, polls, searches, visited, cache.Count) : null;
            polls = searches = visited = 0;
            reportAt = Time.unscaledTime + ReportSeconds;
            return line;
        }
    }
}
