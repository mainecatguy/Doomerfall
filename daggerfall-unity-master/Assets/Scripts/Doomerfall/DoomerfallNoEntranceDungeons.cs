// Doomerfall: the 28 graveyards whose dungeon has no entrance in Daggerfall's own block data (blocks such as GRVEAS10
// and GRVEAS36), so neither Daggerfall Unity nor the Doom town map can enter them. Quests that pick a random dungeon
// skip them (owner, 2026-12-09). The list comes from tools/coven_doors/missing_dungeon_doors.tsv (map ids as in
// MAPS.BSA's map table, the same value as DFRegion.RegionMapTable.MapId).

using System.Collections.Generic;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public static class DoomerfallNoEntranceDungeons
    {
        static readonly HashSet<int> mapIds = new HashSet<int>
        {
            28315200, 180368787, 204487042, 100679902, 430995588, 451971538, 289459164,
            207693282, 295778739, 73488535, 144792954, 11625967, 130158885, 432157516,
            20077758, 435314433, 34760803, 178465785, 1192439045, 549691702, 10766518,
            34885762, 65306613, 163894769, 183841393, 28681107, 382077064, 113673773,
        };

        /// <summary>Set by the quest dungeon pick test only, to measure the pick without the skip.</summary>
        internal static bool TestDisabled;

        /// <summary>The map ids of the dungeons with no entrance.</summary>
        public static IEnumerable<int> MapIds { get { return mapIds; } }

        /// <summary>True when a quest's random dungeon pick must skip this location (map table MapId).</summary>
        public static bool Skip(int mapId)
        {
            return !TestDisabled && mapIds.Contains(mapId);
        }
    }
}
