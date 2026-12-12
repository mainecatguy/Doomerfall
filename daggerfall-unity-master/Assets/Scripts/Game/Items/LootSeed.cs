// Doomerfall: fixed loot seeds. A random loot roll at a fixed place (a dungeon or building treasure pile, or a
// placed enemy's corpse loot) seeds Unity's generator from fixed facts about that place, so every game rolls the
// same loot there. The save, the time, and the player are never inputs. This is the loot seed only; encounter
// seeds are a separate definition.
//
// Each seeded roll saves and restores Unity's and DFRandom's shared state, so nothing else becomes deterministic.
// The player's level, gender, and race still feed the roll itself until area level replaces them.

using System;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Items
{
    public static class LootSeed
    {
        // Salts keep each kind of roll on its own stream, so a pile and an enemy at the same spot differ.
        public const long DungeonPile = 1, InteriorPile = 2, DungeonEnemy = 3, DoomerfallEnemy = 4, QuestFoe = 5, DoomFloorItem = 6, DoomStarterGun = 7;
        // Used by the dungeon converter, which copies Of: a dungeon's fixed lean among Doom pickups (PickupExport.cs).
        public const long DoomPickupLean = 8;
        // A place's gizmo identity (also copied by the converter) and a treasure pile's gizmo roll (DoomerfallGizmos).
        public const long GizmoIdentity = 9, GizmoPile = 10;
        // An enemy spawned at no fixed marker (encounter, guard, quest foe, summon), an enemy rebuilt from a save, and
        // a house container or a shop shelf outside a bridge session (both restock by game day).
        public const long SpawnedEnemy = 11, RestoredEnemy = 12, HouseContainer = 13, PlainShopShelf = 14;
        // A loot table roll that reached LootTables' fallback with no scope open (logged; no live path should).
        public const long UnscopedRoll = 15;
        // Seeds 04 (work/notes/20261212-150803.md): a dungeon's random enemies, a treasure pile's look, a bookshelf's
        // books, a town's houses for sale, the place a map reveals, the weekly faction and region update, a witches'
        // coven's daedra of the day, and a knightly order's armor and house gifts.
        public const long DungeonEnemyPick = 16, PileIcon = 17, Bookshelf = 18, HousesForSale = 19, DiscoverLocation = 20,
            RegionUpdate = 21, CovenDaedra = 22, KnightArmor = 23, KnightHouse = 24, RegionPrices = 25;
        // A city guard's id (DoomerfallGuards): place, game minute, call order.
        public const long GuardId = 26;

        /// <summary>How many loot table rolls reached that fallback this session (diagnostics).</summary>
        public static int UnscopedRolls;
        // Separate streams for the rolls Daggerfall makes after an enemy's spells are set.
        public const long EnemyExtras = 101;

        static int depth;
        static bool hasBlock;
        static int blockMap, blockX, blockZ;
        static string blockName;
        static bool hasEnemy;
        static int enemySeed;

        /// <summary>True while a seeded roll is running.</summary>
        public static bool Active { get { return depth > 0; } }

        /// <summary>Seed from fixed values. Strings mix in by character, so the result never depends on .NET's string hash.</summary>
        public static int Of(long kind, string text, params long[] values)
        {
            ulong h = Mix(14695981039346656037UL, 0x6c6f6f74L); // "loot"
            h = Mix(h, kind);
            foreach (long v in values)
                h = Mix(h, v);
            if (text != null)
                foreach (char c in text)
                    h = Mix(h, c);
            h ^= h >> 32;
            h *= 0x9E3779B97F4A7C15UL;
            h ^= h >> 29;
            return (int)(h ^ (h >> 32));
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

        /// <summary>Runs rolls from this seed, then puts the shared generators back as they were.</summary>
        public struct Scope : IDisposable
        {
            readonly UnityEngine.Random.State unityState;
            readonly uint dfState;
            bool open;

            public Scope(int seed)
            {
                unityState = UnityEngine.Random.state;
                dfState = DFRandom.Seed;
                UnityEngine.Random.InitState(seed);
                DFRandom.Seed = (uint)seed;
                open = true;
                depth++;
            }

            public void Dispose()
            {
                if (!open)
                    return;
                open = false;
                depth--;
                UnityEngine.Random.state = unityState;
                DFRandom.Seed = dfState;
            }
        }

        /// <summary>Dungeon layout code below this call does not know its location, so the layout names the block it builds.</summary>
        public static void BeginDungeonBlock(int mapId, string name, int x, int z)
        {
            hasBlock = true;
            blockMap = mapId;
            blockName = name;
            blockX = x;
            blockZ = z;
        }

        public static void EndDungeonBlock()
        {
            hasBlock = false;
        }

        /// <summary>Seed for something placed in an RDB block at Daggerfall position x, y, z.</summary>
        public static int ForDungeonObject(long kind, string fallbackBlock, int x, int y, int z)
        {
            if (hasBlock)
                return Of(kind, blockName, blockMap, blockX, blockZ, x, y, z);
            // Outside a dungeon layout: the map the player is on, and the block alone.
            int map = GameManager.HasInstance ? GameManager.Instance.PlayerGPS.CurrentMapID : 0;
            return Of(kind, fallbackBlock, map, 0, 0, x, y, z);
        }

        /// <summary>The next EnemyEntity loot roll uses this seed. Cleared by ClearEnemy.</summary>
        public static void SetEnemy(int seed)
        {
            hasEnemy = true;
            enemySeed = seed;
        }

        public static void ClearEnemy()
        {
            hasEnemy = false;
        }

        /// <summary>Takes the pending enemy seed, if a placed enemy is being built.</summary>
        public static bool TakeEnemy(out int seed)
        {
            seed = enemySeed;
            bool had = hasEnemy;
            hasEnemy = false;
            return had;
        }

        // How many enemies of each kind were already seeded at this place in this game minute, so a pack of three
        // guards gets three different rolls. Starts again every game minute.
        static readonly System.Collections.Generic.Dictionary<int, int> spawnedThisMinute = new System.Collections.Generic.Dictionary<int, int>();
        static long spawnedMinute = long.MinValue;

        // A load starts the count again, so a loaded game counts as a fresh one does.
        static LootSeed()
        {
            Serialization.SaveLoadManager.OnStartLoad += saveData => spawnedMinute = long.MinValue;
        }

        /// <summary>
        /// Seed for an enemy that no layout placed: the place (map pixel, map id, building, inside a dungeon), the
        /// game minute, the enemy's type, and how many of that type were already seeded here this minute.
        /// </summary>
        public static int ForSpawnedEnemy(int mobileId)
        {
            return ForHere(SpawnedEnemy, mobileId);
        }

        /// <summary>Seed from the place, the game minute, an id, and how many such seeds were taken here this minute.</summary>
        public static int ForHere(long kind, long id)
        {
            int ordinal;
            return ForHere(kind, id, out ordinal);
        }

        /// <summary>
        /// A 61-bit id from the same fixed inputs as ForHere (place, game minute, how many such ids were taken here this
        /// minute). Two ids at one place and minute differ; the same place and time gives the same id.
        /// </summary>
        public static ulong IdForHere(long kind, long id)
        {
            int ordinal;
            int here = ForHere(kind, id, out ordinal);
            ulong high = (uint)Of(kind, null, here, 1), low = (uint)here;
            return ((high << 32) | low) & ((1UL << 61) - 1);
        }

        static int ForHere(long kind, long id, out int ordinal)
        {
            long minute = GameMinute();
            if (minute != spawnedMinute)
            {
                spawnedThisMinute.Clear();
                spawnedMinute = minute;
            }
            int at = Of(kind, null, PlaceKey(), minute, id);
            spawnedThisMinute.TryGetValue(at, out ordinal);
            spawnedThisMinute[at] = ordinal + 1;
            return Of(kind, null, at, ordinal);
        }

        /// <summary>Seed for a house container or a plain shop shelf: the place, its LoadID, and the game day.</summary>
        public static int ForFurniture(long kind, ulong loadId, int stockedDate)
        {
            return Of(kind, null, PlaceKey(), (long)loadId, stockedDate);
        }

        static long GameMinute()
        {
            if (!DaggerfallUnity.HasInstance || DaggerfallUnity.Instance.WorldTime == null)
                return 0;
            return DaggerfallUnity.Instance.WorldTime.DaggerfallDateTime.ToClassicDaggerfallTime();
        }

        // The place the player is in, from fixed facts only.
        static long PlaceKey()
        {
            long mapId = 0, pixelX = 0, pixelY = 0, building = 0, dungeon = 0;
            if (GameManager.HasInstance)
            {
                PlayerGPS gps = GameManager.Instance.PlayerGPS;
                if (gps)
                {
                    pixelX = gps.CurrentMapPixel.X;
                    pixelY = gps.CurrentMapPixel.Y;
                    mapId = gps.HasCurrentLocation ? gps.CurrentLocation.MapTableData.MapId : -1;
                }
                PlayerEnterExit enterExit = GameManager.Instance.PlayerEnterExit;
                if (enterExit)
                {
                    if (enterExit.IsPlayerInsideBuilding)
                        building = enterExit.BuildingDiscoveryData.buildingKey;
                    dungeon = enterExit.IsPlayerInsideDungeon ? 1 : 0;
                }
            }
            return Of(0, null, mapId, pixelX, pixelY, building, dungeon);
        }
    }
}
