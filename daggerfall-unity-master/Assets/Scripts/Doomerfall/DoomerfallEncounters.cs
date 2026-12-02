// Doomerfall: where Daggerfall's random encounters go in a bridge session. PlayerEntity.SpawnRandomEncounter hands
// each roll here instead of making a Daggerfall creature. On this branch only the outdoor rolls reach it
// (DoomerfallOutdoorPacks); dungeon rolls stay suppressed. Integration's dungeon rest ambushes (randomencounters 01)
// keep their own DoomerfallEncounters with the dungeon part; merged, its handler passes an outdoor roll to
// DoomerfallOutdoorPacks.OnRolled.

using System;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallEncounters
    {
        /// <summary>Set only in a bridge session: (line of sight check, minimum distance, game minute of the roll).</summary>
        public static Action<bool, float, uint> Rolled;
    }
}
