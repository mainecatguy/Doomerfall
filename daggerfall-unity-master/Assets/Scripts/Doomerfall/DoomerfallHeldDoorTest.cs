// Doomerfall test only (-dfheldopenstest): every magically held dungeon door opens on Use, as Castle Daggerfall's foyer
// doors do for a player who teleported in (DoomerfallDoors.CastleFoyerOpens). A paired run in Privateer's Hold can then
// prove Daggerfall's DOOR_OPEN answer reaches the door through the engine (dd_doors.cpp DD_DoorsTick, bugfix 22).

using System;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallHeldDoorTest
    {
        internal static readonly bool Opens = Array.IndexOf(Environment.GetCommandLineArgs(), "-dfheldopenstest") >= 0;
    }
}
