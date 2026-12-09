// Doomerfall test only, run by tools/monster_deaths, tools/area_level/runtime_check.py and tools/real_drops:
//   -dfmonsterquest <quest>   starts a real quest whose random dungeon resolves to the one at the player's location,
//                             and reports its _imp_ foe as -dfmonsterreport does.
//   -dfmonsterreport          logs the _imp_ foe's kills and whether the quest's _mondead_ task triggered.
//   -dfmonsterseed <count>    on first being in a dungeon or building, records that many made-up follower deaths there, so a run
//                             shows what a death costs in a place with many recorded deaths (tools/monster_deaths --seed).
//   -dfmonsterseedpack <n>    puts those deaths n to a made-up pack (members 1..n) instead of one per pack.
//   -dfmonsterseedreal        with -dfmonsterseed (any count): in a dungeon, members 0..n-1 of every real placement instead.

using System;
using System.Collections.Generic;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Utility;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallMonsterQuestTest
    {
        readonly DoomerfallBridge bridge;
        readonly DoomerfallMonsters monsters;
        string quest;
        int lastReported = -1;
        int seed;
        int pack = 1;   // seeded deaths to a made-up placement (members 1..pack)
        bool real;      // -dfmonsterseedreal: seed members 0..pack-1 of the dungeon's real placements instead

        DoomerfallMonsterQuestTest(DoomerfallBridge owner, DoomerfallMonsters list, string questName, int seedCount)
        {
            bridge = owner;
            monsters = list;
            quest = questName;
            seed = seedCount;
        }

        // Null without any of the flags.
        internal static DoomerfallMonsterQuestTest Create(DoomerfallBridge owner, DoomerfallMonsters list)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfmonsterquest");
            int seedAt = Array.IndexOf(args, "-dfmonsterseed");
            int seedCount = 0;
            if (seedAt >= 0 && seedAt + 1 < args.Length)
                int.TryParse(args[seedAt + 1], out seedCount);
            if (at < 0 && seedCount <= 0 && Array.IndexOf(args, "-dfmonsterreport") < 0)
                return null;
            DoomerfallMonsterQuestTest test = new DoomerfallMonsterQuestTest(owner, list, at >= 0 && at + 1 < args.Length ? args[at + 1] : null, seedCount);
            int packAt = Array.IndexOf(args, "-dfmonsterseedpack");
            if (packAt >= 0 && packAt + 1 < args.Length && int.TryParse(args[packAt + 1], out test.pack))
                test.pack = Math.Max(1, Math.Min(4095, test.pack));
            test.real = Array.IndexOf(args, "-dfmonsterseedreal") >= 0;
            return test;
        }

        // DoomerfallMonsters, at each poll while in game.
        internal void Poll()
        {
            Start();
            Seed();
            Report();
        }

        // Made-up followers (member 1) of made-up placements: Doom has no such monster, so they only fill the list.
        void Seed()
        {
            GameManager game = GameManager.Instance;
            bool building = game.PlayerEnterExit.IsPlayerInsideBuilding;
            if (seed <= 0 || !(building || game.PlayerEnterExit.IsPlayerInsideDungeon))
                return;
            int map = game.PlayerGPS.CurrentLocation.MapTableData.MapId;
            int buildingKey = building ? game.PlayerEnterExit.BuildingDiscoveryData.buildingKey : 0;
            if (real)
            {
                SeedReal(map);
                return;
            }
            ulong placementMask = (1UL << (int)(Dfb.MONSTER_TAG_SHIFT - Dfb.MONSTER_MEMBER_BITS)) - 1;
            for (int i = 0; i < seed; i++)
            {
                ulong placement = (0x5EED000000UL + (ulong)(i / pack)) & placementMask;
                ulong id = ((ulong)Dfb.MONSTER_TAG << (int)Dfb.MONSTER_TAG_SHIFT) | (placement << (int)Dfb.MONSTER_MEMBER_BITS) | (ulong)(i % pack + 1);
                string key = id.ToString("x16");
                if (!monsters.IsDead(id))
                    monsters.RecordDeath(key, new DoomerfallMonsters.Death { mapId = map, interior = building, building = buildingKey, rolled = true });
            }
            bridge.LogLine(string.Format("monsters: test seeded {0} follower deaths in map {1} building {2}, {3} to a pack", seed, map, buildingKey, pack));
            seed = 0;
            monsters.OnRequest();
        }

        // Members 0..pack-1 of each of the dungeon's real placements, so Doom's planner must leave those mooks out.
        void SeedReal(int map)
        {
            List<ulong> leaders = new List<ulong>(monsters.PlacementLeaders());
            if (leaders.Count == 0)
                return;     // the placements are built later in this poll; seeded at the next one
            int count = 0;
            foreach (ulong leader in leaders)
                for (int member = 0; member < pack; member++)
                {
                    ulong id = leader | (ulong)member;
                    if (monsters.IsDead(id))
                        continue;
                    monsters.RecordDeath(id.ToString("x16"), new DoomerfallMonsters.Death { mapId = map, rolled = true });
                    count++;
                }
            bridge.LogLine(string.Format("monsters: test seeded {0} deaths on {1} real placements in map {2}, members 0-{3}", count, leaders.Count, map, pack - 1));
            seed = 0;
            monsters.OnRequest();
        }

        void Start()
        {
            if (string.IsNullOrEmpty(quest))
                return;
            GameManager game = GameManager.Instance;
            if (game.PlayerEnterExit.IsPlayerInside || !game.PlayerGPS.HasCurrentLocation || !game.PlayerGPS.CurrentLocation.HasDungeon)
                return;
            string name = quest;
            quest = null;
            DFLocation location = game.PlayerGPS.CurrentLocation;
            Quest started = QuestMachine.Instance.ParseQuest(name, QuestMachine.Instance.GetQuestSourceText(name));
            Place place = started != null ? started.GetPlace(new Symbol("_mondung_")) : null;
            if (place == null)
            {
                bridge.LogLine("error: quest " + name + " did not parse with its dungeon place");
                return;
            }
            string rolled = place.SiteDetails.locationName;
            // Doom has one converted dungeon, so the test points the quest's dungeon at it. Its markers are the real ones.
            const BindingFlags Any = BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static;
            object[] markerArgs = { location, null, null };
            typeof(Place).GetMethod("EnumerateDungeonQuestMarkers", Any).Invoke(place, markerArgs);
            SiteDetails site = new SiteDetails
            {
                questUID = started.UID,
                siteType = SiteTypes.Dungeon,
                mapId = location.MapTableData.MapId,
                locationId = location.Exterior.ExteriorData.LocationId,
                regionIndex = location.RegionIndex,
                regionName = location.RegionName,
                locationName = location.Name,
                questSpawnMarkers = (QuestMarker[])markerArgs[1],
                questItemMarkers = (QuestMarker[])markerArgs[2],
            };
            typeof(Place).GetField("siteDetails", Any).SetValue(place, site);
            QuestMachine.Instance.StartQuest(started);
            bridge.LogLine(string.Format("monsters: started quest {0} uid {1}; rolled {2}, test site {3} with {4} spawn markers", name, started.UID, rolled, location.Name, site.questSpawnMarkers.Length));
        }

        void Report()
        {
            Quest found = null;
            foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests())
            {
                Quest candidate = QuestMachine.Instance.GetQuest(uid);
                if (candidate != null && candidate.GetFoe(new Symbol("_imp_")) != null)
                    found = candidate;
            }
            if (found == null)
                return;
            Foe foe = found.GetFoe(new Symbol("_imp_"));
            Task task = found.GetTask(new Symbol("_mondead_"));
            bool triggered = task != null && task.IsTriggered;
            int state = foe.KillCount * 2 + (triggered ? 1 : 0);
            if (state == lastReported)
                return;
            lastReported = state;
            bridge.LogLine(string.Format("monsters: quest {0} kills {1}, injured {2}, killed task triggered {3}", found.UID, foe.KillCount, foe.InjuredTrigger, triggered));
        }
    }
}
