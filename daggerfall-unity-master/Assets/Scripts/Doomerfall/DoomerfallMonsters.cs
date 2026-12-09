// Doomerfall: Daggerfall's side of monster deaths. Runs only in a bridge session.
//
// A monster id is tag (3 bits, value 5) | placement hash (49) | pack member (12). Each Daggerfall enemy is one
// encounter, and its leader is member 0. Doom reports each death once per id. This ledger makes it count once across
// saves, loads, and re-entry, so every dead mook stays dead. Only a leader's death is the Daggerfall enemy's death: it
// updates the quest foe, rolls the drop with Daggerfall's loot tables, and keeps the drop so a rebuilt dungeon can show
// it again. Each monster list also carries the area facts Doom's encounter planner needs. A random encounter
// (DoomerfallEncounters) is one more encounter in its dungeon's list, an ambush, kept here until its leader dies.
//
// Quest foes outside dungeons use the same packs. In a town building, a foe at a building marker is listed like a
// dungeon's, with the town's area facts. A 'create foe' ambush that Daggerfall places in a building or dungeon
// (CreateFoe calls AmbushPlaced) becomes a quest placement too: its Daggerfall copy is made inert, and an ambush record
// in this ledger keeps where it stands, so the pack is there again on re-entry and after a load until its leader dies.
// Every quest pack is added on top of the place's seeded army with its own ids (gamedesign.md, Handling multiple
// enemies). Outdoors (a town street or the wilderness) there is no seeded army: a 'create foe' ambush and a random
// encounter (DoomerfallOutdoorPacks) are each one outdoor ambush record with the place's facts, and Doom is asked once
// to plan and spawn its pack near the player. A random outdoor pack is forgotten once the player goes inside or more
// than a map pixel away, and Doom is then told it is gone (product owner's temporary rule).
// Doom also reports a quest leader's first damage, and is told when the quest removes a foe.

using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Utility;
using FullSerializer;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallMonsters : MonoBehaviour
    {
        const float PollSeconds = 0.25f;
        const float DoomPerDaggerfall = 0.75f;
        const float FoeMemberSpacing = 48f;   // Doom units between a quest foe's members
        const string LedgerFile = "DoomerfallMonsters.json";
        const ulong PlacementMask = (1UL << (int)(Dfb.MONSTER_TAG_SHIFT - Dfb.MONSTER_MEMBER_BITS)) - 1;
        const ulong MemberMask = (1UL << (int)Dfb.MONSTER_MEMBER_BITS) - 1;
        const int RandomEnemyRecord = 15, FixedEnemyRecord = 16, EditorArchive = 199;

        public sealed class Death
        {
            public int mapId;
            public int x, y, z;          // Daggerfall units within the dungeon, whole so a rebuilt pile keeps its identity.
            public bool rolled;
            public ItemData_v1[] drop;   // in play; in a save written before compact records, also there
            public int building;         // the building key when it died in a town building (interior is true), else 0
            public bool interior;
            // In the save file: drop in DoomerfallItemCodec's compact form. Read into drop on load; null in play,
            // unless that record could not be read, when it is kept as it was for the next save.
            public string items;
        }

        // One 'create foe' member Daggerfall placed: a quest placement until its leader dies or its quest ends.
        public sealed class QuestAmbush
        {
            public ulong questUid;
            public string foe;
            public int wave, member;     // CreateFoe's spawn counter, and which of that spawn's foes it is
            public int mapId, building;
            public bool interior;
            public float x, y, z;        // Doom units within the space, z up
            public bool outdoor;         // in a town street or the wilderness: Doom keeps it near the player
            // Outdoors only: the facts Doom plans the pack with (DoomerfallOutdoorPacks.Place).
            public int genome, locationId, region, areaLevel, pixelX, pixelY;
            public string place, placeName, regionName;
            // A random encounter (no quest): the enemy Daggerfall chose, whether its leader died, and whether the
            // player has left it (Doom is told it is gone, then the record goes).
            public bool random, leaderDead, left;
            public int enemy = -1;
        }

        /// <summary>A random encounter's pack in a dungeon: its leader's id, where it stands (Doom units in the dungeon's
        /// space), and the enemy Daggerfall chose.</summary>
        public sealed class Ambush
        {
            public string id;
            public int mapId;
            public int enemy;
            public float x, y, z;
        }

        /// <summary>A quest foe's encounter in a dungeon or town building (questsfull 05): where its leader stands (Doom
        /// units in the space) and its enemy type. Kept once the leader is dead, so Doom still plans the pack and its living
        /// followers stay like any pack's, also after the quest has ended.</summary>
        public sealed class QuestPack
        {
            public int mapId, building;
            public bool interior;
            public float x, y, z;
            public int enemy;
        }

        [fsObject("v1")]
        public sealed class LedgerData
        {
            public Dictionary<string, Death> deaths = new Dictionary<string, Death>();
            public List<Ambush> ambushes = new List<Ambush>();               // random encounters (rest ambushes)
            public Dictionary<string, QuestAmbush> questAmbushes = new Dictionary<string, QuestAmbush>();
            public long nextAmbush;      // every quest ambush placement takes the next number; saved, so an id is never reused
            // Outdoor quest ambushes: how many of a foe's quest items ("quest uid:foe symbol") a leader has dropped, so a
            // later wave brings no copy (owner, 2026-12-01).
            public Dictionary<string, int> questItemsDropped = new Dictionary<string, int>();
            public Dictionary<string, QuestPack> questPacks = new Dictionary<string, QuestPack>();   // by leader id
        }

        /// <summary>Set only in a bridge session. CreateFoe calls it for each foe it placed near the player.</summary>
        public static Action<Quest, Symbol, int, int, GameObject> AmbushPlaced;

        struct PendingAmbush { public Quest quest; public Symbol foe; public int wave, member; public GameObject copy; }
        readonly List<PendingAmbush> pendingAmbushes = new List<PendingAmbush>();
        readonly Dictionary<string, GameObject> ambushCopies = new Dictionary<string, GameObject>();


        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        LedgerData ledger = new LedgerData();
        readonly Dictionary<ulong, MobileTypes> placements = new Dictionary<ulong, MobileTypes>();
        readonly HashSet<ulong> piled = new HashSet<ulong>();
        readonly List<DfbMonster> rows = new List<DfbMonster>();
        readonly List<DfbMonster> sendRows = new List<DfbMonster>();
        int placementsMap = -1, placementsLevel = 1, lastSpace;
        int placeMap = -1, placeBuilding;      // where the current list is for: a dungeon, or a building when placeInterior
        bool placeInterior;
        DfbEncounterArea area;
        string areaLocation = string.Empty, areaRegion = string.Empty, areaType = string.Empty;
        static int[][] dungeonPrefix;   // per region, the dungeon index of each map table entry
        uint generation;
        ulong lastHash;
        bool resend;
        float nextPoll;
        // Doom is sent a place's whole list (its dead too) once, on entry, a load, or Doom's request. After that it is
        // sent only changed living rows (DFB_KIND_MONSTERS_CHANGES): Doom killed the new dead itself, and a removed row
        // needs no news, so a death costs no list traffic however many deaths the place has.
        bool fullWanted = true;
        readonly Dictionary<ulong, uint> sentLive = new Dictionary<ulong, uint>();   // living rows Doom has: id, state
        // Each place's deaths in the order they were recorded, so a poll never walks other places' deaths.
        readonly Dictionary<string, List<string>> placeDeaths = new Dictionary<string, List<string>>();
        static readonly List<string> NoDeaths = new List<string>();
        // Each place's dead as one bit per pack member, 256 members to a mask, so a whole list carries a pack's dead in
        // one DFB_KIND_MONSTERS_DEAD event (a cleared slaughter dungeon is thousands of deaths but far fewer packs).
        sealed class DeadMask { public ulong leader; public uint first; public ulong b0, b1, b2, b3; }
        sealed class PlaceMasks { public readonly List<DeadMask> list = new List<DeadMask>(); public readonly Dictionary<ulong, DeadMask> find = new Dictionary<ulong, DeadMask>(); }
        readonly Dictionary<string, PlaceMasks> placeMasks = new Dictionary<string, PlaceMasks>();
        int dropsChecked;   // how many of the current place's deaths ShowDrops has seen since the space was entered
        readonly List<ulong> outdoorNew = new List<ulong>();        // outdoor ambushes Doom has not been asked for yet
        readonly HashSet<ulong> outdoorGone = new HashSet<ulong>(); // and ones it has been told to remove
        // Every foe listed as living, so one the quest removes (even as it ends) can be told to leave.
        readonly Dictionary<ulong, Foe> listed = new Dictionary<ulong, Foe>();
        DoomerfallMonsterQuestTest questTest; // Test only, null without -dfmonsterquest, -dfmonsterreport or -dfmonsterseed.

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            bridge = owner;
            sync = positionSync;
            questTest = DoomerfallMonsterQuestTest.Create(owner, this);
            DaggerfallWorkshop.Game.Utility.StartGameBehaviour.OnStartGame += OnStartGame;
            AmbushPlaced = OnAmbushPlaced;
        }

        void OnDestroy()
        {
            DaggerfallWorkshop.Game.Utility.StartGameBehaviour.OnStartGame -= OnStartGame;
            AmbushPlaced = null;
        }

        void OnStartGame(object sender, EventArgs e)
        {
            if (SaveLoadManager.Instance != null && SaveLoadManager.Instance.LoadInProgress)
                return;
            ledger = new LedgerData();
            IndexDeaths();
            LoadCount++;
            listed.Clear();
            outdoorNew.Clear();
            outdoorGone.Clear();
            ForgetSpace();
        }

        // A held new character's dungeon exists before OnStartGame fires, so the last character's dead list must go first.
        internal void ForgetWorld()
        {
            ledger = new LedgerData();
            IndexDeaths();
            ForgetSpace();
        }

        void ForgetSpace()
        {
            piled.Clear();
            dropsChecked = 0;
            lastHash = 0;
            resend = true;
            fullWanted = true;
        }

        internal void OnRequest()
        {
            resend = true;
            fullWanted = true;
        }

        static string PlaceKey(int mapId, bool interior, int building)
        {
            return interior ? mapId + "/" + building : mapId.ToString();
        }

        List<string> DeathsHere()
        {
            List<string> keys;
            return placeDeaths.TryGetValue(PlaceKey(placeMap, placeInterior, placeBuilding), out keys) ? keys : NoDeaths;
        }

        /// <summary>Records a death in the ledger and its place's index. The key must not be recorded yet.</summary>
        internal void RecordDeath(string key, Death death)
        {
            ledger.deaths[key] = death;
            string place = PlaceKey(death.mapId, death.interior, death.building);
            List<string> keys;
            if (!placeDeaths.TryGetValue(place, out keys))
                placeDeaths[place] = keys = new List<string>();
            keys.Add(key);
            MarkDead(place, Convert.ToUInt64(key, 16));
        }

        void MarkDead(string place, ulong id)
        {
            PlaceMasks masks;
            if (!placeMasks.TryGetValue(place, out masks))
                placeMasks[place] = masks = new PlaceMasks();
            ulong leader = id & ~MemberMask;
            uint member = (uint)(id & MemberMask);
            DeadMask mask;
            if (!masks.find.TryGetValue(leader | (member >> 8), out mask))   // member >> 8 is under 16: it fits the member bits
            {
                mask = new DeadMask { leader = leader, first = member & ~255u };
                masks.find[leader | (member >> 8)] = mask;
                masks.list.Add(mask);
            }
            int bit = (int)(member & 63);
            switch ((member >> 6) & 3)
            {
                case 0: mask.b0 |= 1UL << bit; break;
                case 1: mask.b1 |= 1UL << bit; break;
                case 2: mask.b2 |= 1UL << bit; break;
                default: mask.b3 |= 1UL << bit; break;
            }
        }

        List<DeadMask> DeadMasksHere()
        {
            PlaceMasks masks;
            return placeMasks.TryGetValue(PlaceKey(placeMap, placeInterior, placeBuilding), out masks) ? masks.list : null;
        }

        void IndexDeaths()
        {
            placeDeaths.Clear();
            placeMasks.Clear();
            Dictionary<string, Death> all = ledger.deaths;
            ledger.deaths = new Dictionary<string, Death>(all.Count);
            foreach (KeyValuePair<string, Death> entry in all)
                RecordDeath(entry.Key, entry.Value);
        }

        // Must equal EnemyRoster.Hash in the dungeon converter.
        internal static ulong PlacementHash(int mapId, string block, int blockX, int blockZ, int x, int y, int z, int record, int mobileId)
        {
            ulong h = 14695981039346656037UL;
            foreach (long v in new long[] { mapId, blockX, blockZ, x, y, z, record, mobileId })
                h = Mix(h, v);
            foreach (char c in block)
                h = Mix(h, c);
            h ^= h >> 32;
            h *= 0x9E3779B97F4A7C15UL;
            h ^= h >> 29;
            return h;
        }

        static ulong Mix(ulong h, long v)
        {
            for (int k = 0; k < 8; k++)
            {
                h ^= (byte)(v >> (8 * k));
                h *= 1099511628211UL;
            }
            return h;
        }

        static ulong MakeId(ulong hash, int member)
        {
            return ((ulong)Dfb.MONSTER_TAG << (int)Dfb.MONSTER_TAG_SHIFT) | ((hash & PlacementMask) << (int)Dfb.MONSTER_MEMBER_BITS) | ((ulong)member & MemberMask);
        }

        static ulong FoeHash(ulong questUid, string symbol)
        {
            ulong h = Mix(14695981039346656037UL, (long)questUid);
            foreach (char c in symbol)
                h = Mix(h, c);
            h ^= h >> 32;
            h *= 0x9E3779B97F4A7C15UL;
            return h ^ (h >> 29);
        }

        // One encounter per quest foe member, so a foe with several members has one leader per member.
        static ulong FoeMemberHash(ulong foeHash, int member)
        {
            ulong h = Mix(foeHash, member);
            h ^= h >> 32;
            h *= 0x9E3779B97F4A7C15UL;
            return h ^ (h >> 29);
        }

        // One encounter per ambush foe: the foe, CreateFoe's spawn counter, and the foe within that spawn.
        static ulong AmbushHash(ulong foeHash, int wave, int member)
        {
            return FoeMemberHash(Mix(foeHash, 0x41000000L + wave), member);
        }

        static bool IsLeader(ulong id)
        {
            return (id & MemberMask) == 0;
        }

        static string Key(ulong id)
        {
            return id.ToString("x16");
        }

        void Update()
        {
            if (bridge.DoomLoading) // Doom is not reading the bridge; the poll carries on after the hold
                return;
            if (Time.unscaledTime < nextPoll && !resend)
                return;
            nextPoll = Time.unscaledTime + PollSeconds;
            if (sync.LoadRunning || !GameManager.HasInstance || !sync.InGame)
                return;
            if (questTest != null)
                questTest.Poll();

            RecordAmbushes();
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            MarkLeftPacks();
            DoomerfallQuestStandIns.WatchCalm(bridge, listed);
            if (peer.worldContext == Dfb.WORLD_EXTERIOR)
                SendOutdoor();
            if (peer.worldContext != Dfb.WORLD_DUNGEON && peer.worldContext != Dfb.WORLD_INTERIOR)
                return;
            Transform space = sync.ItemSpace(ref peer);
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            bool interior = peer.worldContext == Dfb.WORLD_INTERIOR;
            if (!space || (interior ? !enter.IsPlayerInsideBuilding : !enter.IsPlayerInsideDungeon))
                return;
            int map = GameManager.Instance.PlayerGPS.CurrentLocation.MapTableData.MapId;
            if (!interior && map != peer.spaceTarget)
                return;
            if (space.GetInstanceID() != lastSpace)
            {
                lastSpace = space.GetInstanceID();
                ForgetSpace();
            }
            placeInterior = interior;
            placeMap = map;
            placeBuilding = interior ? enter.BuildingDiscoveryData.buildingKey : 0;
            if (interior)
                BuildInterior(map, peer.spaceTarget);
            else
                BuildPlacements(map);
            ShowDrops(space);
            ulong hash = CollectRows();
            bool full = fullWanted;
            resend = false;
            if (hash == lastHash && !full)
                return;
            lastHash = hash;
            fullWanted = false;
            Publish(ref peer, full);
        }

        void BuildPlacements(int map)
        {
            if (placementsMap == map)
                return;
            placementsMap = map;
            placements.Clear();
            DaggerfallDungeon dungeon = GameManager.Instance.PlayerEnterExit.Dungeon;
            DFLocation location = dungeon.Summary.LocationData;
            int areaLevel = placementsLevel = DoomerfallDrops.AreaLevel(location);
            DoomerfallDrops.EnemyPicker picker = new DoomerfallDrops.EnemyPicker(location.Dungeon.RecordElement.Header.LocationId,
                dungeon.Summary.DungeonType, areaLevel, dungeon.RandomMonsterVariance, DaggerfallUnity.Settings.AlternateRandomEnemySelection);
            foreach (DFLocation.DungeonBlock block in location.Dungeon.Blocks)
            {
                DFBlock data = DaggerfallUnity.Instance.ContentReader.BlockFileReader.GetBlock(block.BlockName);
                if (data.RdbBlock.ObjectRootList == null)
                    continue;
                foreach (DFBlock.RdbObjectRoot group in data.RdbBlock.ObjectRootList)
                {
                    if (group.RdbObjects == null)
                        continue;
                    foreach (DFBlock.RdbObject obj in group.RdbObjects)
                    {
                        if (obj.Type != DFBlock.RdbResourceTypes.Flat || obj.Resources.FlatResource.TextureArchive != EditorArchive)
                            continue;
                        int record = obj.Resources.FlatResource.TextureRecord;
                        if (record != RandomEnemyRecord && record != FixedEnemyRecord)
                            continue;
                        int mobile = obj.Resources.FlatResource.FactionOrMobileId;
                        ulong hash = PlacementHash(map, block.BlockName, block.X, block.Z, obj.XPos, obj.YPos, obj.ZPos, record, mobile);
                        placements[hash & PlacementMask] = record == RandomEnemyRecord
                            ? picker.PickRandom(hash, obj.Resources.FlatResource.Flags, obj.YPos, block.WaterLevel)
                            : DoomerfallDrops.PickFixed(mobile, obj.Resources.FlatResource.IsCustomData, obj.YPos, block.WaterLevel);
                    }
                }
            }
            BuildArea(location, dungeon.Summary.DungeonType, areaLevel);
            bridge.LogLine(string.Format("monsters: {0} has {1} placements at area level {2} ({3})", location.Name, placements.Count, areaLevel, DoomerfallAreaLevels.Status()));
            bridge.LogLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "encounters: facts map {0} dungeonIndex {1} locationId {2} name '{3}' region {4} '{5}' world {6:F1},{7:F1} type {8} theme {9} areaLevel {10} seedOffset {11}",
                area.mapId, area.dungeonIndex, area.locationId, areaLocation, area.regionIndex, areaRegion, area.worldX, area.worldY,
                area.dungeonType, areaType, area.areaLevel, area.seedOffset));
        }

        // A town building has no seeded army. Its quest packs plan from the town's facts: the town's area level and region,
        // and a place key from the town's map id, so every building of a town draws from the same fixed armies. Towns
        // have no encounter theme, so the planner leans only by region (it logs "no theme row" for "Town").
        void BuildInterior(int map, int spaceTarget)
        {
            int key = -2 - (map * 4096 + (placeBuilding & 4095));
            if (placementsMap == key && area.mapId == spaceTarget)
                return;
            placementsMap = key;
            placements.Clear();
            DFLocation location = GameManager.Instance.PlayerGPS.CurrentLocation;
            int areaLevel = placementsLevel = DoomerfallDrops.AreaLevel(location);
            DFPosition pixel = MapsFile.LongitudeLatitudeToMapPixel(location.MapTableData.Longitude, location.MapTableData.Latitude);
            area = new DfbEncounterArea
            {
                mapId = spaceTarget,                                // Doom's id for this interior, which its planner matches
                dungeonIndex = -1 - location.MapTableData.MapId,    // never a dungeon's index
                locationId = (int)location.Exterior.RecordElement.Header.LocationId,
                regionIndex = location.RegionIndex,
                worldX = pixel.X + 0.5f,
                worldY = pixel.Y + 0.5f,
                dungeonType = -1,
                areaLevel = areaLevel,
                seedOffset = 0,
            };
            areaLocation = location.Name ?? string.Empty;
            areaRegion = location.RegionName ?? string.Empty;
            areaType = "Town";
            bridge.LogLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "encounters: facts building {0} of map {1} space {2} name '{3}' region {4} '{5}' areaLevel {6}",
                placeBuilding, map, spaceTarget, areaLocation, area.regionIndex, areaRegion, areaLevel));
        }

        void BuildArea(DFLocation location, DFRegion.DungeonTypes type, int areaLevel)
        {
            DFPosition pixel = MapsFile.LongitudeLatitudeToMapPixel(location.MapTableData.Longitude, location.MapTableData.Latitude);
            area = new DfbEncounterArea
            {
                mapId = location.MapTableData.MapId,
                dungeonIndex = DungeonIndex(location.RegionIndex, location.LocationIndex),
                locationId = location.Dungeon.RecordElement.Header.LocationId,
                regionIndex = location.RegionIndex,
                worldX = pixel.X + 0.5f,
                worldY = pixel.Y + 0.5f,
                dungeonType = (int)type,
                areaLevel = areaLevel,
                seedOffset = 0,
            };
            areaLocation = location.Name ?? string.Empty;
            areaRegion = location.RegionName ?? string.Empty;
            // The theme Doom's planner uses: a main quest dungeon's story theme, otherwise the dungeon type's name.
            areaType = DoomerfallAreaLevels.StoryTheme(area.mapId) ?? type.ToString();
        }

        // Counts the map table entries with a dungeon, region by region in file order. Built once per run.
        int DungeonIndex(int region, int index)
        {
            MapsFile maps = DaggerfallUnity.Instance.ContentReader.MapFileReader;
            if (dungeonPrefix == null)
            {
                dungeonPrefix = new int[maps.RegionCount][];
                int total = 0;
                for (int r = 0; r < maps.RegionCount; r++)
                {
                    DFRegion data = maps.GetRegion(r);
                    int count = data.MapTable != null ? data.MapTable.Length : 0;
                    dungeonPrefix[r] = new int[count];
                    for (int i = 0; i < count; i++)
                    {
                        dungeonPrefix[r][i] = total;
                        if (data.MapTable[i].DungeonType != DFRegion.DungeonTypes.NoDungeon)
                            total++;
                    }
                }
                bridge.LogLine("encounters: " + total + " dungeons in the map tables");
            }
            if (region < 0 || region >= dungeonPrefix.Length || index < 0 || index >= dungeonPrefix[region].Length)
                return -1;
            return dungeonPrefix[region][index];
        }

        // Every foe assigned to a marker in this dungeon or building, by id.
        void ForEachQuestFoe(Action<Foe, QuestMarker, ulong> visit)
        {
            SiteLink[] links = placeInterior
                ? QuestMachine.Instance.GetSiteLinks(SiteTypes.Building, placeMap, placeBuilding)
                : QuestMachine.Instance.GetSiteLinks(SiteTypes.Dungeon, placeMap);
            if (links == null)
                return;
            HashSet<ulong> seen = new HashSet<ulong>();
            foreach (SiteLink link in links)
            {
                Quest quest = QuestMachine.Instance.GetQuest(link.questUID);
                Place place = quest != null ? quest.GetPlace(link.placeSymbol) : null;
                if (place == null)
                    continue;
                VisitMarker(quest, place.SiteDetails.selectedMarker, seen, visit);
                if (place.SiteDetails.questSpawnMarkers != null)
                    foreach (QuestMarker marker in place.SiteDetails.questSpawnMarkers)
                        VisitMarker(quest, marker, seen, visit);
            }
        }

        static void VisitMarker(Quest quest, QuestMarker marker, HashSet<ulong> seen, Action<Foe, QuestMarker, ulong> visit)
        {
            if (marker.targetResources == null)
                return;
            foreach (Symbol target in marker.targetResources)
            {
                Foe foe = quest.GetResource(target) as Foe;
                if (foe == null)
                    continue;
                ulong hash = FoeHash(quest.UID, foe.Symbol.Name);
                if (seen.Add(hash))
                    visit(foe, marker, hash);
            }
        }

        // The quest foe whose encounter this mook belongs to, and which foe member that encounter stands for.
        Foe FindFoe(ulong id, out int foeMember)
        {
            ulong want = (id >> (int)Dfb.MONSTER_MEMBER_BITS) & PlacementMask;
            foeMember = 0;
            QuestAmbush ambush;
            if (ledger.questAmbushes.TryGetValue(Key(MakeId(want, 0)), out ambush))
            {
                foeMember = 1000 + ambush.wave * 8 + ambush.member;
                return AmbushFoe(ambush);
            }
            foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests())
            {
                Quest quest = QuestMachine.Instance.GetQuest(uid);
                if (quest == null)
                    continue;
                foreach (QuestResource resource in quest.GetAllResources(typeof(Foe)))
                {
                    Foe foe = (Foe)resource;
                    ulong hash = FoeHash(uid, foe.Symbol.Name);
                    for (int member = 0; member < Math.Max(1, foe.SpawnCount); member++)
                        if ((FoeMemberHash(hash, member) & PlacementMask) == want)
                        {
                            foeMember = member;
                            return foe;
                        }
                }
            }
            return null;
        }

        static Foe AmbushFoe(QuestAmbush ambush)
        {
            Quest quest = QuestMachine.Instance.GetQuest(ambush.questUid);
            return quest != null ? quest.GetFoe(new Symbol(ambush.foe)) : null;
        }

        bool InPlace(int mapId, bool interior, int building)
        {
            return mapId == placeMap && interior == placeInterior && (!interior || building == placeBuilding);
        }

        void OnAmbushPlaced(Quest quest, Symbol foe, int wave, int member, GameObject copy)
        {
            DoomerfallGuards.MakeInert(copy);
            pendingAmbushes.Add(new PendingAmbush { quest = quest, foe = foe, wave = wave, member = member, copy = copy });
        }

        // Each foe CreateFoe placed since the last poll becomes an ambush record where Daggerfall put it, in Doom units
        // within the building or dungeon. Daggerfall places them in its own copy of the space Doom shows.
        void RecordAmbushes()
        {
            if (pendingAmbushes.Count == 0)
                return;
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            bool interior = enter.IsPlayerInsideBuilding;
            Transform space = interior ? (enter.Interior ? enter.Interior.transform : null) : enter.IsPlayerInsideDungeon && enter.Dungeon ? enter.Dungeon.transform : null;
            float units = DoomPerDaggerfall / MeshReader.GlobalScale;
            foreach (PendingAmbush p in pendingAmbushes)
            {
                bool outdoor = !enter.IsPlayerInside;
                if (!p.copy || p.quest == null || (!space && !outdoor))
                {
                    bridge.LogLine(string.Format("monsters: ambush {0} wave {1} member {2} not relayed; its space is gone",
                        p.foe != null ? p.foe.Name : "?", p.wave, p.member));
                    continue;
                }
                // CreateFoe's spawn counter restarts when its task runs again, and two actions can create the same foe,
                // so the id comes from the ledger's own saved sequence instead.
                ulong hash = AmbushHash(FoeHash(p.quest.UID, p.foe.Name), (int)(ledger.nextAmbush++ & 0x7FFFFFFF), 0);
                string key = Key(MakeId(hash, 0));
                Vector3 local = outdoor ? Vector3.zero : space.InverseTransformPoint(p.copy.transform.position);
                QuestAmbush a = outdoor ? DoomerfallOutdoorPacks.Place() : new QuestAmbush();
                a.questUid = p.quest.UID;
                a.foe = p.foe.Name;
                a.wave = p.wave;
                a.member = p.member;
                a.mapId = GameManager.Instance.PlayerGPS.CurrentLocation.MapTableData.MapId;
                a.building = interior ? enter.BuildingDiscoveryData.buildingKey : 0;
                a.interior = interior;
                a.x = local.x * units;
                a.y = local.z * units;
                a.z = local.y * units;
                a.outdoor = outdoor;
                ledger.questAmbushes[key] = a;
                ambushCopies[key] = p.copy;
                if (outdoor)
                    outdoorNew.Add(Convert.ToUInt64(key, 16));
                resend = true;
                bridge.LogLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                    "monsters: ambush {0} quest {1} foe {2} wave {3} member {4} at doom {5:F1},{6:F1},{7:F1} in {8} {9} building {10}",
                    key, p.quest.QuestName, p.foe.Name, p.wave, p.member, a.x, a.y, a.z, outdoor ? "outdoors" : interior ? "building" : "dungeon", a.mapId, a.building));
            }
            pendingAmbushes.Clear();
        }

        /// <summary>Counts loads and new games: Doom forgets its outdoor list on each (DoomerfallOutdoorPacks).</summary>
        internal int LoadCount { get; private set; }

        // A grid pack's id (DoomerfallOutdoorPacks) names its home cell: placement bit 48 marks a grid pack, bit 47 a town
        // pack (Doom holds a town pack's living records back while it is not listed: dd_monsters.cpp IsTownPack), the
        // cell in bits 24-35 (x) and 12-22 (z), and a fixed mark in bits 0-11. Members are member 0..N-1 of Doom's plan.
        const ulong GridBit = 1UL << 48, GridTownBit = 1UL << 47, GridMark = 0xA5C;
        const ulong GridCellBits = (0xFFFUL << 24) | (0x7FFUL << 12);

        internal static bool GridPackId(long cx, long cz, bool town, out ulong id)
        {
            id = 0;
            if (cx < 0 || cx > 0xFFF || cz < 0 || cz > 0x7FF)
                return false;
            id = MakeId(GridBit | (town ? GridTownBit : 0) | (ulong)cx << 24 | (ulong)cz << 12 | GridMark, 0);
            return true;
        }

        internal static bool IsGridPack(ulong id)
        {
            ulong placement = (id >> (int)Dfb.MONSTER_MEMBER_BITS) & PlacementMask;
            return (id >> (int)Dfb.MONSTER_TAG_SHIFT) == Dfb.MONSTER_TAG && (placement & ~(GridTownBit | GridCellBits)) == (GridBit | GridMark);
        }

        /// <summary>Sends a grid pack with its home's facts and its spot of the moment (Daggerfall world units). Nothing is
        /// recorded here: the pack is a function of its cell and the game time.</summary>
        internal void SendGridPack(ulong id, MobileTypes enemy, QuestAmbush facts, double spotX, double spotZ)
        {
            SendOutdoorFacts(facts);
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_OUTDOOR_FOE;
            e.tic = (uint)Time.frameCount;
            e.monster = new DfbMonster { id = id, state = Dfb.MONSTER_AMBUSH, enemyType = (int)enemy, x = (float)spotX, y = (float)spotZ };
            bridge.Send(ref e);
            bridge.LogLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "encounters: outdoor {0:x16} {1} sent at {2:F0},{3:F0} ({4} '{5}' area level {6})", id, enemy, spotX, spotZ, facts.place, facts.placeName, facts.areaLevel));
        }

        /// <summary>A grid pack left Daggerfall's reach, or a town pack phased out at dawn.</summary>
        internal void ExpireGridPack(ulong id)
        {
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_OUTDOOR_FOE;
            e.tic = (uint)Time.frameCount;
            e.monster = new DfbMonster { id = id, state = Dfb.MONSTER_EXPIRED };
            bridge.Send(ref e);
            bridge.LogLine(string.Format("encounters: outdoor {0:x16} expired", id));
        }

        // A random outdoor pack is left behind when the player goes inside or more than one map pixel away from where it
        // was rolled (the product owner's temporary rule: they are not kept once the player leaves that area).
        void MarkLeftPacks()
        {
            bool inside = GameManager.Instance.PlayerEnterExit.IsPlayerInside;
            DFPosition pixel = GameManager.Instance.PlayerGPS.CurrentMapPixel;
            foreach (KeyValuePair<string, QuestAmbush> entry in ledger.questAmbushes)
            {
                QuestAmbush a = entry.Value;
                if (!a.random || a.left || (!inside && Math.Abs(pixel.X - a.pixelX) <= 1 && Math.Abs(pixel.Y - a.pixelY) <= 1))
                    continue;
                a.left = true;
                bridge.LogLine(string.Format("encounters: outdoor {0} left behind ({1})", entry.Key, inside ? "went inside" : "moved away"));
            }
        }

        // Doom is asked once for each outdoor ambush's pack, after the place's facts. It is told to remove a quest pack
        // whose foe the quest removed or whose quest has ended, and a random pack the player has left behind.
        void SendOutdoor()
        {
            List<string> forget = null;
            foreach (KeyValuePair<string, QuestAmbush> entry in ledger.questAmbushes)
            {
                QuestAmbush a = entry.Value;
                if (!a.outdoor || ledger.deaths.ContainsKey(entry.Key))
                    continue;
                ulong id = Convert.ToUInt64(entry.Key, 16);
                Foe foe = a.random ? null : AmbushFoe(a);
                bool over = a.random ? a.left : foe == null || Gone(foe) || QuestMachine.Instance.GetQuest(a.questUid).QuestComplete;
                if (over ? !outdoorGone.Add(id) : !outdoorNew.Contains(id))
                    continue;
                if (!over && foe != null)
                    listed[id] = foe;
                if (!over)
                {
                    DoomerfallQuestStandIns.ResendCalm();
                    SendOutdoorFacts(a);
                }
                DfbEvent e = default(DfbEvent);
                e.kind = Dfb.KIND_OUTDOOR_FOE;
                e.tic = (uint)Time.frameCount;
                e.monster = new DfbMonster
                {
                    id = id,
                    state = over ? Dfb.MONSTER_GONE : a.random ? Dfb.MONSTER_AMBUSH : Dfb.MONSTER_PLACE,
                    enemyType = a.random ? a.enemy : foe != null ? (int)foe.FoeType : -1,
                };
                bridge.Send(ref e);
                bridge.LogLine(string.Format("monsters: outdoor {0} {1} {2} ({3})", a.random ? "encounter" : "ambush", entry.Key, over ? "gone" : "asked for", a.foe));
                if (over && a.random)
                    (forget = forget ?? new List<string>()).Add(entry.Key);
            }
            outdoorNew.Clear();
            if (forget != null)
                foreach (string key in forget)
                {
                    ledger.questAmbushes.Remove(key);
                    outdoorGone.Remove(Convert.ToUInt64(key, 16));
                }
        }

        // The outdoor facts go as an encounter area with generation 0, which no monster list uses.
        void SendOutdoorFacts(QuestAmbush a)
        {
            DfbEvent facts = default(DfbEvent);
            facts.kind = Dfb.KIND_ENCOUNTER_AREA;
            facts.tic = (uint)Time.frameCount;
            facts.encounterArea = new DfbEncounterArea
            {
                generation = 0,
                mapId = a.mapId,
                dungeonIndex = a.genome,
                locationId = a.locationId,
                regionIndex = a.region,
                worldX = a.pixelX + 0.5f,
                worldY = a.pixelY + 0.5f,
                dungeonType = -1,
                areaLevel = Math.Max(1, a.areaLevel),
                seedOffset = 0,
            };
            bridge.Send(ref facts);
            uint saved = generation;
            generation = 0;
            SendText(Dfb.ENCOUNTER_LOCATION_NAME, a.placeName ?? string.Empty);
            SendText(Dfb.ENCOUNTER_REGION_NAME, a.regionName ?? string.Empty);
            SendText(Dfb.ENCOUNTER_DUNGEON_TYPE, a.place ?? "Wilderness");
            generation = saved;
        }

        // Removed by the quest ('remove foe'). Doom is told it is gone. A calmed foe ('restrain foe') stays, and Doom is
        // told it is calm (DoomerfallQuestStandIns.WatchCalm).
        static bool Gone(Foe foe)
        {
            return foe.IsHidden;
        }

        // For -dfquestfoetest: whether Doom has been sent this foe.
        internal bool HasListed(Foe foe)
        {
            return listed.ContainsValue(foe);
        }

        // Doom reports a quest leader's first damage, which is Daggerfall's 'injured' foe.
        internal void OnHurt(ulong id)
        {
            int foeMember;
            Foe foe = FindFoe(id, out foeMember);
            if (foe == null || foe.InjuredTrigger)
                return;
            foe.SetInjured();
            bridge.LogLine(string.Format("monsters: hurt {0}, quest foe {1} injured", Key(id), foe.Symbol.Name));
        }

        readonly HashSet<ulong> questRowIds = new HashSet<ulong>();

        // A quest foe's encounter row, living or with a dead leader, remembered in the ledger for when its quest ends.
        void AddQuestRow(ulong id, float x, float y, float z, int enemy)
        {
            rows.Add(new DfbMonster { id = id, state = Dfb.MONSTER_PLACE, x = x, y = y, z = z, enemyType = enemy });
            questRowIds.Add(id);
            string key = Key(id);
            if (!ledger.questPacks.ContainsKey(key))
                ledger.questPacks[key] = new QuestPack { mapId = placeMap, interior = placeInterior, building = placeBuilding, x = x, y = y, z = z, enemy = enemy };
        }

        ulong CollectRows()
        {
            rows.Clear();
            questRowIds.Clear();
            float units = DoomPerDaggerfall / MeshReader.GlobalScale;
            ForEachQuestFoe((foe, marker, hash) =>
            {
                Vector3 local = new Vector3(marker.dungeonX * RDBLayout.RDBSide, 0, marker.dungeonZ * RDBLayout.RDBSide) + marker.flatPosition;
                for (int member = 0; member < foe.SpawnCount; member++)
                {
                    ulong id = MakeId(FoeMemberHash(hash, member), 0);   // the leader of this member's encounter
                    // Member 0 stands on the marker. Later members keep the old 48-unit grid offsets, so leaders of
                    // one foe do not start stuck inside each other.
                    float dx = (member % 3) * FoeMemberSpacing, dy = (member / 3) * FoeMemberSpacing;
                    if (Gone(foe))
                    {
                        listed[id] = foe;   // removed by the quest: listed below as gone
                        ledger.questPacks.Remove(Key(id));
                    }
                    else
                    {
                        // A dead leader's encounter is still listed (Doom also has the leader as dead), so its living
                        // followers come back on the next visit like any pack's (questsfull 05).
                        if (!ledger.deaths.ContainsKey(Key(id)))
                            listed[id] = foe;
                        AddQuestRow(id, local.x * units + dx, local.z * units + dy, local.y * units, (int)foe.FoeType);
                    }
                }
            });
            foreach (Ambush ambush in ledger.ambushes)
                if (InPlace(ambush.mapId, false, 0) && !ledger.deaths.ContainsKey(ambush.id))
                    rows.Add(new DfbMonster { id = Convert.ToUInt64(ambush.id, 16), state = Dfb.MONSTER_AMBUSH, x = ambush.x, y = ambush.y, z = ambush.z, enemyType = ambush.enemy });
            foreach (KeyValuePair<string, QuestAmbush> entry in ledger.questAmbushes)
            {
                QuestAmbush a = entry.Value;
                Foe foe = !a.outdoor && InPlace(a.mapId, a.interior, a.building) ? AmbushFoe(a) : null;
                if (foe != null)
                    listed[Convert.ToUInt64(entry.Key, 16)] = foe;
                if (foe != null && Gone(foe))
                    ledger.questPacks.Remove(entry.Key);
                else if (foe != null)
                    AddQuestRow(Convert.ToUInt64(entry.Key, 16), a.x, a.y, a.z, (int)foe.FoeType);
            }
            // Dead quest leaders whose quest no longer lists them (it ended): their packs stay.
            foreach (KeyValuePair<string, QuestPack> entry in ledger.questPacks)
            {
                QuestPack q = entry.Value;
                ulong id = Convert.ToUInt64(entry.Key, 16);
                if (InPlace(q.mapId, q.interior, q.building) && !questRowIds.Contains(id) && ledger.deaths.ContainsKey(entry.Key))
                    rows.Add(new DfbMonster { id = id, state = Dfb.MONSTER_PLACE, x = q.x, y = q.y, z = q.z, enemyType = q.enemy });
            }
            foreach (KeyValuePair<ulong, Foe> entry in listed)
                if (Gone(entry.Value))
                    rows.Add(new DfbMonster { id = entry.Key, state = Dfb.MONSTER_GONE });
            ulong hashOut = 17;
            foreach (DfbMonster row in rows)
                hashOut = ((hashOut ^ row.id) * 1099511628211UL) ^ row.state;
            return hashOut;
        }

        static readonly int EventBytes = System.Runtime.InteropServices.Marshal.SizeOf(typeof(DfbEvent));

        // full: the whole list, with the area facts and every death recorded here (as pack masks). Otherwise only the living rows
        // Doom does not have yet in that state (a new foe or ambush, or a foe the quest removed).
        void Publish(ref DfbUzState peer, bool full)
        {
            sendRows.Clear();
            foreach (DfbMonster row in rows)
            {
                uint was;
                if (full || !sentLive.TryGetValue(row.id, out was) || was != row.state)
                    sendRows.Add(row);
            }
            sentLive.Clear();
            foreach (DfbMonster row in rows)
                sentLive[row.id] = row.state;
            long started = System.Diagnostics.Stopwatch.GetTimestamp();
            // The dead go as one event per pack (per 256 members), not one per death.
            List<DeadMask> dead = full ? DeadMasksHere() : null;
            int deadCount = dead != null ? dead.Count : 0;
            if (!full && sendRows.Count == 0)
            {
                bridge.LogLine(string.Format("monsters: living rows changed for target {0}, nothing new for Doom; 0 bytes", peer.spaceTarget));
                return;
            }
            generation++;
            DoomerfallQuestStandIns.ResendCalm();
            int events = 2 + sendRows.Count + deadCount;
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_MONSTERS_BEGIN;
            e.tic = (uint)Time.frameCount;
            e.worldItems.generation = generation;
            e.worldItems.context = peer.worldContext;
            e.worldItems.target = peer.spaceTarget;
            e.worldItems.count = (uint)sendRows.Count;
            bridge.Send(ref e);
            if (full)
            {
                DfbEvent facts = default(DfbEvent);
                facts.kind = Dfb.KIND_ENCOUNTER_AREA;
                facts.tic = (uint)Time.frameCount;
                facts.encounterArea = area;
                facts.encounterArea.generation = generation;
                bridge.Send(ref facts);
                SendText(Dfb.ENCOUNTER_LOCATION_NAME, areaLocation);
                SendText(Dfb.ENCOUNTER_REGION_NAME, areaRegion);
                SendText(Dfb.ENCOUNTER_DUNGEON_TYPE, areaType);
                events += 4;
            }
            foreach (DfbMonster row in sendRows)
            {
                DfbEvent item = default(DfbEvent);
                item.kind = Dfb.KIND_MONSTER;
                item.tic = (uint)Time.frameCount;
                item.monster = row;
                item.monster.generation = generation;
                bridge.Send(ref item);
            }
            for (int i = 0; i < deadCount; i++)
            {
                DeadMask m = dead[i];
                DfbEvent item = default(DfbEvent);
                item.kind = Dfb.KIND_MONSTERS_DEAD;
                item.tic = (uint)Time.frameCount;
                item.monstersDead = new DfbMonstersDead { leader = m.leader, generation = generation, first = m.first, bits0 = m.b0, bits1 = m.b1, bits2 = m.b2, bits3 = m.b3 };
                bridge.Send(ref item);
            }
            e.kind = full ? Dfb.KIND_MONSTERS_END : Dfb.KIND_MONSTERS_CHANGES;
            bridge.Send(ref e);
            double ms = (System.Diagnostics.Stopwatch.GetTimestamp() - started) * 1000.0 / System.Diagnostics.Stopwatch.Frequency;
            bridge.LogLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "monsters: {0} {1} has {2} rows and {3} dead in {4} pack masks for target {5}; {6} events, {7} bytes, {8:F3} ms",
                full ? "list" : "changes", generation, sendRows.Count, full ? DeathsHere().Count : 0, deadCount, peer.spaceTarget, events, events * EventBytes, ms));
        }

        void SendText(uint field, string text)
        {
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_ENCOUNTER_TEXT;
            e.tic = (uint)Time.frameCount;
            e.encounterText.generation = generation;
            e.encounterText.field = field;
            byte[] bytes = Encoding.UTF8.GetBytes(text);
            int count = Math.Min(bytes.Length, 40);
            while (count > 0 && count < bytes.Length && (bytes[count] & 0xC0) == 0x80)
                count--;    // never cut a character in half
            e.encounterText.SetText(bytes, count);
            bridge.Send(ref e);
        }

        /// <summary>Adds a random encounter's pack to its dungeon's list. An ambush made from the same seed again (the
        /// same dungeon and game minute) is the same pack, so it is not added twice. False when it was already there.</summary>
        internal bool AddAmbush(ulong placementHash, int map, MobileTypes enemy, float x, float y, float z)
        {
            string key = Key(MakeId(placementHash, 0));
            foreach (Ambush known in ledger.ambushes)
                if (known.id == key)
                    return false;
            ledger.ambushes.Add(new Ambush { id = key, mapId = map, enemy = (int)enemy, x = x, y = y, z = z });
            resend = true;
            return true;
        }

        static MobileTypes AmbushEnemy(LedgerData data, ulong leader)
        {
            string key = Key(leader);
            foreach (Ambush ambush in data.ambushes)
                if (ambush.id == key)
                    return (MobileTypes)ambush.enemy;
            return MobileTypes.None;
        }

        /// <summary>The leader id of each seeded placement in the current dungeon (empty until it is built).</summary>
        internal IEnumerable<ulong> PlacementLeaders()
        {
            foreach (ulong placement in placements.Keys)
                yield return MakeId(placement, 0);
        }

        internal bool IsDead(ulong id)
        {
            return ledger.deaths.ContainsKey(Key(id));
        }

        internal void OnDeath(ulong id, int target, float x, float y, float z)
        {
            OnDeath(id, Dfb.WORLD_DUNGEON, target, x, y, z);
        }

        // A death in a building is kept under Daggerfall's building, since Doom's interior target is only a session id.
        internal void OnDeath(ulong id, uint context, int target, float x, float y, float z, double worldX = 0, double worldZ = 0)
        {
            string key = Key(id);
            if (ledger.deaths.ContainsKey(key))
            {
                bridge.LogLine("monsters: repeat death ignored " + key);
                return;
            }
            // A grid pack's dead are Doom's monster records (the world table, saved in the chunk records), not ledger deaths.
            if (IsGridPack(id))
            {
                bridge.LogLine(string.Format("monsters: death {0}, outdoor grid pack member {1}", key, id & MemberMask));
                return;
            }
            // A random outdoor pack's dead are not kept: the pack is forgotten once the player leaves it. Its leader
            // drops nothing from Daggerfall's tables yet, as outdoor piles cannot be shown in Doom.
            QuestAmbush pack;
            if (ledger.questAmbushes.TryGetValue(Key(MakeId(id >> (int)Dfb.MONSTER_MEMBER_BITS, 0)), out pack) && pack.random)
            {
                pack.leaderDead |= IsLeader(id);
                bridge.LogLine(string.Format("monsters: death {0}, outdoor encounter {1} {2}", key, pack.foe, IsLeader(id) ? "leader" : "follower " + (id & MemberMask)));
                return;
            }
            bool interior = context == Dfb.WORLD_INTERIOR;
            if (interior && !placeInterior)
                bridge.LogLine("monsters: death " + key + " in a building Daggerfall has not listed yet; kept under map " + placeMap);
            RecordDeath(key, new Death
            {
                mapId = interior ? placeMap : target,
                interior = interior,
                building = interior ? placeBuilding : 0,
                x = Mathf.RoundToInt(x / DoomPerDaggerfall),
                y = Mathf.RoundToInt(y / DoomPerDaggerfall),
                z = Mathf.RoundToInt(z / DoomPerDaggerfall),
                rolled = !IsLeader(id),
            });
            if (!IsLeader(id))
            {
                // A follower: recorded only so it stays dead. It rolls no drop and is not the Daggerfall enemy, and Doom,
                // which killed it, needs no news of it.
                bridge.LogLine(string.Format("monsters: death {0} target {1}, follower {2}, recorded only", key, target, id & MemberMask));
                return;
            }
            GameObject copy;
            if (ambushCopies.TryGetValue(key, out copy))
            {
                ambushCopies.Remove(key);
                if (copy)
                    Destroy(copy);   // Daggerfall's inert copy of the ambush foe; the kill is counted below, not by it
            }
            int foeMember;
            Foe foe = FindFoe(id, out foeMember);
            if (foe != null)
            {
                foe.SetInjured();
                foe.IncrementKills();
                QuestAmbush ambushed;
                if (ledger.questAmbushes.TryGetValue(key, out ambushed) && ambushed.outdoor)
                    ledger.deaths[key].rolled = DoomerfallQuestStandIns.DropOutdoorFoeItems(bridge, foe, ledger.questItemsDropped, worldX, worldZ);
            }
            bridge.LogLine(string.Format("monsters: death {0} target {1}, leader, quest foe {2}, kills {3}", key, target, foe != null ? foe.Symbol.Name : "none", foe != null ? foe.KillCount : 0));
            resend = true;
        }

        // Looks only at this place's deaths recorded since the last poll (all of them once per space).
        void ShowDrops(Transform space)
        {
            List<string> here = DeathsHere();
            for (; dropsChecked < here.Count; dropsChecked++)
            {
                string key = here[dropsChecked];
                Death death = ledger.deaths[key];
                ulong id = Convert.ToUInt64(key, 16);
                if (!death.rolled)
                    Roll(death, id);
                if (death.drop == null || death.drop.Length == 0 || !piled.Add(id))
                    continue;
                float scale = MeshReader.GlobalScale;
                Vector3 at = space.TransformPoint(new Vector3(death.x * scale, death.z * scale, death.y * scale));
                int[] icons = DaggerfallLootDataTables.randomTreasureIconIndices;
                // LoadID 0 until the serializer is gone: this ledger, not Daggerfall's scene save, keeps the pile.
                DaggerfallLoot loot = GameObjectHelper.CreateLootContainer(LootContainerTypes.DroppedLoot, InventoryContainerImages.Chest, at, space,
                    DaggerfallLootDataTables.randomTreasureArchive, icons[(int)(id % (ulong)icons.Length)]);
                SerializableLootContainer serializer = loot.GetComponent<SerializableLootContainer>();
                if (serializer)
                    DestroyImmediate(serializer);
                loot.LoadID = id;
                loot.Items.DeserializeItems(death.drop);
                bridge.LogLine(string.Format("monsters: drop for {0} has {1} items", key, loot.Items.Count));
            }
        }

        // Rolled once. The result is saved, so a load or a rebuilt dungeon cannot roll it again.
        void Roll(Death death, ulong id)
        {
            death.rolled = true;
            MobileTypes type = MobileTypes.None;
            DaggerfallUnityItem[] queued = null;
            if (!IsLeader(id))
                return;     // Followers never roll; only the leader is the Daggerfall enemy.
            int foeMember;
            Foe foe = FindFoe(id, out foeMember);
            int lootSeed;
            if (foe != null)
            {
                type = foe.FoeType;
                queued = DoomerfallQuestStandIns.QuestItemsOnce(foe, foe.GetClonedItemQueue(), ledger.questItemsDropped);
                lootSeed = QuestFoeLootSeed(death.mapId, foe, foeMember);
            }
            else
            {
                // A placement id is built only from the dungeon, block, marker, and pack member, so it is a fixed fact.
                lootSeed = LootSeed.Of(LootSeed.DoomerfallEnemy, null, (long)(id & ((1UL << (int)Dfb.MONSTER_TAG_SHIFT) - 1)));
                if (!placements.TryGetValue((id >> (int)Dfb.MONSTER_MEMBER_BITS) & PlacementMask, out type)
                    && (type = AmbushEnemy(ledger, id)) == MobileTypes.None)
                    bridge.LogLine("monsters: no Daggerfall placement for " + Key(id) + ", so no drop");
            }
            ItemCollection items = DoomerfallDrops.RollEnemy(type, placementsLevel, queued, lootSeed);
            death.drop = items.SerializeItems();
            bridge.LogLine(string.Format("monsters: rolled {0} as {1}, {2} items", Key(id), type, items.Count));
        }

        // A quest's UID differs in every save, so a foe's loot seed uses the dungeon, the quest's name, the foe's
        // symbol, and the foe member instead.
        static int QuestFoeLootSeed(int mapId, Foe foe, int foeMember)
        {
            string quest = foe.ParentQuest != null ? foe.ParentQuest.QuestName : string.Empty;
            return LootSeed.Of(LootSeed.QuestFoe, quest + "/" + foe.Symbol.Name, mapId, foeMember);
        }

        // True when the location record keeps this dead mook (its corpse, or that it is gone) in that dungeon's record.
        // Set by DoomerfallLocations, which restores those followers' deaths after a load (RestoreFollower).
        internal Func<int, ulong, bool> RecordKeepsMook;

        // A follower's death is only "stays dead", and the location record already keeps every dead mook of a dungeon,
        // so the saved death ledger leaves those out: a cleared slaughter dungeon is thousands of them. Leaders stay,
        // with their drops and quest meaning.
        internal void WriteLedger(string folder)
        {
            LedgerData saved = new LedgerData { nextAmbush = ledger.nextAmbush };
            foreach (KeyValuePair<string, int> entry in ledger.questItemsDropped)
                if (QuestMachine.Instance.GetQuest(ulong.Parse(entry.Key.Substring(0, entry.Key.IndexOf(':')))) != null)
                    saved.questItemsDropped[entry.Key] = entry.Value;
            int left = 0;
            foreach (KeyValuePair<string, Death> entry in ledger.deaths)
            {
                ulong id = Convert.ToUInt64(entry.Key, 16);
                if (!IsLeader(id) && entry.Value.rolled && (entry.Value.drop == null || entry.Value.drop.Length == 0)
                    && RecordKeepsMook != null && RecordKeepsMook(entry.Value.mapId, id))
                {
                    left++;
                    continue;
                }
                saved.deaths[entry.Key] = Packed(entry.Value);
            }
            // An ambush whose leader is dead and rolled is over: Doom keeps its living followers, the ledger its dead.
            foreach (Ambush ambush in ledger.ambushes)
            {
                Death leader;
                if (!ledger.deaths.TryGetValue(ambush.id, out leader) || !leader.rolled)
                    saved.ambushes.Add(ambush);
            }
            // A quest ambush whose quest is over can never be listed again. A random outdoor pack stays until it is left.
            foreach (KeyValuePair<string, QuestAmbush> entry in ledger.questAmbushes)
                if (entry.Value.random || QuestMachine.Instance.GetQuest(entry.Value.questUid) != null)
                    saved.questAmbushes[entry.Key] = entry.Value;
            foreach (KeyValuePair<string, QuestPack> entry in ledger.questPacks)
                if (ledger.deaths.ContainsKey(entry.Key))
                    saved.questPacks[entry.Key] = entry.Value;
            File.WriteAllText(Path.Combine(folder, LedgerFile), SaveLoadManager.Serialize(typeof(LedgerData), saved, false), new UTF8Encoding(false));
            bridge.LogLine(string.Format("monsters: ledger written with {0} deaths, {1} ambushes, {2} quest ambushes, {3} followers left to the location record, drops {4}",
                saved.deaths.Count, saved.ambushes.Count, saved.questAmbushes.Count, left, DoomerfallItemCodec.Form));
        }

        /// <summary>The save file's form of a death: its drop compact, not in full item JSON.</summary>
        internal static Death Packed(Death d)
        {
            if (d.drop == null)
                return d;   // no drop, or an unreadable record kept in items
            return new Death { mapId = d.mapId, x = d.x, y = d.y, z = d.z, rolled = d.rolled, building = d.building, interior = d.interior, items = DoomerfallItemCodec.Pack(d.drop) };
        }

        /// <summary>Reads compact drops back into each death's drop. A save from before compact records has them in drop already.</summary>
        internal static void UnpackDrops(LedgerData data, Action<string> log)
        {
            foreach (KeyValuePair<string, Death> entry in data.deaths)
            {
                Death d = entry.Value;
                if (d == null || d.items == null)
                    continue;
                try
                {
                    d.drop = DoomerfallItemCodec.Unpack(d.items);
                    d.items = null;
                }
                catch (Exception e)
                {
                    log("monsters: ERROR death " + entry.Key + " drop record unreadable, kept as it was for the next save: " + e.Message);
                }
            }
        }

        // A follower whose death the location record kept (WriteLedger left it out of this file).
        internal void RestoreFollower(ulong id, int mapId, float x, float y, float z)
        {
            string key = Key(id);
            if (IsLeader(id) || ledger.deaths.ContainsKey(key))
                return;
            RecordDeath(key, new Death { mapId = mapId, x = Mathf.RoundToInt(x), y = Mathf.RoundToInt(y), z = Mathf.RoundToInt(z), rolled = true });
            resend = true;
            fullWanted = true;   // Doom did not report this one, so it learns of it from a whole list
        }

        internal void ReadLedger(string folder)
        {
            string path = Path.Combine(folder, LedgerFile);
            ledger = File.Exists(path) ? (LedgerData)SaveLoadManager.Deserialize(typeof(LedgerData), File.ReadAllText(path)) ?? new LedgerData() : new LedgerData();
            if (ledger.deaths == null)
                ledger.deaths = new Dictionary<string, Death>();
            if (ledger.ambushes == null)
                ledger.ambushes = new List<Ambush>();
            if (ledger.questAmbushes == null)
                ledger.questAmbushes = new Dictionary<string, QuestAmbush>();
            if (ledger.questItemsDropped == null)
                ledger.questItemsDropped = new Dictionary<string, int>();
            if (ledger.questPacks == null)
                ledger.questPacks = new Dictionary<string, QuestPack>();
            UnpackDrops(ledger, bridge.LogLine);
            IndexDeaths();
            LoadCount++;
            listed.Clear();
            outdoorNew.Clear();     // a loaded outdoor pack is in Doom's own save
            outdoorGone.Clear();
            ambushCopies.Clear();   // Daggerfall's own load rebuilt its copies; they stay frozen by the bridge's DisableAI
            pendingAmbushes.Clear();
            ForgetSpace();
            bridge.LogLine("monsters: ledger restored with " + ledger.deaths.Count + " deaths");
        }
    }
}
