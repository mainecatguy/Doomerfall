// Doomerfall: Daggerfall's outdoor random encounters (a town at night, the wilderness) as Doom mook packs. Runs only in
// a bridge session.
//
// Daggerfall decides when and what. PlayerEntity.Update's own spawn loop stays suppressed outdoors in a session (it
// also rolls the reputation and banishment guards, which are not relayed to Doom outdoors yet). Instead this runs
// Daggerfall's own IntermittentEnemySpawn for every game minute that passes outdoors, with the loop's swimming and ship
// gates and its stop at the first spawn, so the rolls, the 12-minute windows and the odds are Daggerfall's. A jump of
// more than an hour (fast travel, jail) is not caught up, as PlayerEntity skips those with PreventEnemySpawns.
//
// The roll arrives through PlayerEntity.SpawnRandomEncounter (DoomerfallEncounters.Rolled). Daggerfall's own
// ChooseRandomEnemy (climate table, area level) picks the enemy with Unity's generator seeded from the place and the
// game minute, then restored, so the same place at the same minute is the same encounter. No Daggerfall creature is
// made: the monster ledger records an outdoor ambush and Doom spawns a pack planned by the encounter planner, exactly as
// a dungeon placement at that area level (gamedesign.md: "the overworld's variety comes from fixed seeds based on the
// region"). OnEncounter is raised, which ends a rest as in Daggerfall.

using DaggerfallConnect;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallOutdoorPacks : MonoBehaviour
    {
        const uint MaxCatchUpMinutes = 60;      // a rest tick is 10 minutes; fast travel and jail are days
        const int WildernessGenome = -2000000;  // the wilderness genome is per region: WildernessGenome - region index

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        DoomerfallMonsters monsters;
        uint lastMinute;
        bool haveMinute;

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync, DoomerfallMonsters monsterLedger)
        {
            bridge = owner;
            sync = positionSync;
            monsters = monsterLedger;
            DoomerfallEncounters.Rolled = OnRolled;
        }

        void OnDestroy()
        {
            DoomerfallEncounters.Rolled = null;
        }

        void Update()
        {
            if (sync.LoadRunning || !GameManager.HasInstance || !sync.InGame || GameManager.Instance.PlayerEntity == null)
            {
                haveMinute = false;
                return;
            }
            GameManager game = GameManager.Instance;
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            bool outside = peer.worldContext == Dfb.WORLD_EXTERIOR && !game.PlayerEnterExit.IsPlayerInside;
            uint now = DaggerfallUnity.Instance.WorldTime.DaggerfallDateTime.ToClassicDaggerfallTime();
            if (!outside || !haveMinute || now <= lastMinute || now - lastMinute > MaxCatchUpMinutes)
            {
                lastMinute = now;
                haveMinute = outside;
                return;
            }
            PlayerEntity player = game.PlayerEntity;
            for (uint minute = lastMinute + 1; minute <= now; minute++)
            {
                if (game.PlayerEnterExit.IsPlayerSwimming || game.TransportManager.IsOnShip())
                    continue;
                bool prevent = player.PreventEnemySpawns;
                player.PreventEnemySpawns = false;
                bool spawned = player.IntermittentEnemySpawn(minute);
                player.PreventEnemySpawns = prevent;
                if (spawned)
                    break;
            }
            lastMinute = now;
        }

        /// <summary>A roll from PlayerEntity.IntermittentEnemySpawn. Outdoors it becomes an outdoor pack.</summary>
        internal void OnRolled(bool lineOfSightCheck, float minDistance, uint minute)
        {
            GameManager game = GameManager.Instance;
            if (game.PlayerEnterExit.IsPlayerInside)
            {
                bridge.LogLine("encounters: a random encounter rolled inside at minute " + minute + "; only outdoor ones reach Doom on this branch");
                return;
            }
            DoomerfallMonsters.Ambush place = Place();
            ulong seed = DoomerfallMonsters.OutdoorSeed(place.genome, minute);
            Random.State saved = Random.state;
            Random.InitState((int)(seed ^ (seed >> 32)));
            MobileTypes enemy = RandomEncounters.ChooseRandomEnemy(false);
            Random.state = saved;
            if (enemy == MobileTypes.None)
            {
                bridge.LogLine("encounters: outdoor roll at minute " + minute + " chose no enemy (" + place.place + " by day)");
                return;
            }
            if (monsters.AddOutdoorEncounter(place, enemy, seed, minute))
                game.RaiseOnEncounterEvent();
        }

        /// <summary>
        /// The facts an outdoor pack is planned with, where the player stands now. A town (inside its location
        /// rectangle) uses the facts its buildings use: its map id as the genome, so its streets and buildings draw from
        /// the same armies. The wilderness uses its region as the genome and the map pixel for the regional leaning.
        /// The area level is the danger here, which is also what ChooseRandomEnemy picked the enemy with.
        /// </summary>
        internal static DoomerfallMonsters.Ambush Place()
        {
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            DFPosition pixel = gps.CurrentMapPixel;
            DoomerfallMonsters.Ambush a = new DoomerfallMonsters.Ambush
            {
                outdoor = true,
                pixelX = pixel.X,
                pixelY = pixel.Y,
                region = gps.CurrentRegionIndex,
                regionName = gps.CurrentRegionName ?? string.Empty,
                areaLevel = Mathf.Max(1, DoomerfallAreaLevels.ForCurrentDanger()),
            };
            if (gps.IsPlayerInLocationRect && gps.HasCurrentLocation)
            {
                DFLocation location = gps.CurrentLocation;
                a.mapId = location.MapTableData.MapId;
                a.genome = -1 - location.MapTableData.MapId;
                a.locationId = (int)location.Exterior.RecordElement.Header.LocationId;
                a.placeName = location.Name ?? string.Empty;
                a.place = "Town";
            }
            else
            {
                a.mapId = -1;
                a.genome = WildernessGenome - a.region;
                a.locationId = 0;
                a.placeName = "Wilderness";
                a.place = "Wilderness";
            }
            return a;
        }
    }
}
