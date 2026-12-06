// Doomerfall: fixed seeds for Daggerfall's dungeon rest ambushes (owner, 2026-12-04: "the world has the same drops,
// encounters, shops, etc., at the same times"; gamedesign/decisions/20261204-deterministic-world-seeds-owner.md).
//
// Whether an ambush happens, which enemy, and where it stands come only from the place and the game minute:
//  - The roll (PlayerEntity.IntermittentEnemySpawn, with Daggerfall's own odds, gates and any formula override) runs
//    inside a dungeon with Unity's shared generator seeded from the dungeon's map id and the minute. The generator is
//    put back afterwards. Outdoors and in buildings the roll is left exactly as it was (outdoor encounters are the
//    outdoor pack grid's, DoomerfallOutdoorPacks).
//  - The spot belongs to a 4 x 3.2 x 4 m cell of the dungeon's own space. The ambush stands at a seeded bearing from the
//    cell's centre, at a distance chosen so that a player anywhere in the cell is between Daggerfall's 8 m dungeon
//    minimum and FoeSpawner's 20 m, as before. The spot must be open floor (FoeSpawner's clearance test) joined to the
//    cell by a straight line, as FoeSpawner's ray from the player was: the line runs from the cell's anchor, the first
//    open floor of a fixed pattern of points in the cell. Only the dungeon's fixed geometry is tested, never doors,
//    action models, enemies, loot or the player, so neither the player's exact spot and facing nor play history enter it.
// Live combat randomness is untouched. Runs only in a bridge session (DoomerfallEncounters sets PlayerEntity's hook).

using System;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallEncounterSeeds
    {
        internal const float CellMeters = 4f;
        internal const float MaxDistance = 20f;     // FoeSpawner's default
        const float CellHeight = 3.2f;              // dungeon cells are this tall
        const int DungeonTries = 128;
        const float OverlapSphereRadius = 0.65f;    // FoeSpawner's clearance test
        const float SeparationDistance = 1.25f;
        const float RayStartAbove = 1.5f;
        const float RayLength = CellHeight + 4f;
        const float StandHeight = 1f;               // the straight-line test runs this far above both floors
        static readonly float HalfDiagonal = CellMeters * 0.5f * Mathf.Sqrt(2f);

        internal static ulong Hash(params long[] values)
        {
            ulong h = 14695981039346656037UL;
            foreach (long v in values)
                for (int k = 0; k < 8; k++)
                {
                    h ^= (byte)(v >> (8 * k));
                    h *= 1099511628211UL;
                }
            h ^= h >> 32;
            h *= 0x9E3779B97F4A7C15UL;
            return h ^ (h >> 29);
        }

        /// <summary>The roll's seed in a dungeon: its map id and the minute.</summary>
        internal static ulong DungeonRollSeed(int map, uint minute)
        {
            return Hash(0x726f6c6c64756e00L, map, minute);
        }

        /// <summary>Runs draw with Unity's shared generator seeded, then puts the generator back.</summary>
        internal static T Seeded<T>(ulong seed, Func<T> draw)
        {
            UnityEngine.Random.State saved = UnityEngine.Random.state;
            UnityEngine.Random.InitState(unchecked((int)(seed ^ (seed >> 32))));
            try
            {
                return draw();
            }
            finally
            {
                UnityEngine.Random.state = saved;
            }
        }

        /// <summary>PlayerEntity's hook: Daggerfall's own encounter roll for this minute, seeded from the dungeon it is
        /// rolled in. Anywhere else, and outside Daggerfall's spawn windows, the roll runs unchanged.</summary>
        internal static bool Roll(uint minute, Func<uint, bool> roll)
        {
            GameManager game = GameManager.Instance;
            if ((minute / 12) % 12 != 0 || game.PlayerEnterExit == null || !game.PlayerEnterExit.IsPlayerInsideDungeon || !game.PlayerGPS.HasCurrentLocation)
                return roll(minute);
            return Seeded(DungeonRollSeed(game.PlayerGPS.CurrentLocation.MapTableData.MapId, minute), () => roll(minute));
        }

        // The distance from a cell's centre that keeps a player anywhere in the cell between minDistance and 20 m.
        static float RingDistance(float minDistance)
        {
            float near = minDistance + HalfDiagonal, far = Mathf.Max(near, MaxDistance - HalfDiagonal);
            return UnityEngine.Random.Range(near, far);
        }

        /// <summary>A dungeon rest ambush, with its seed (also its id) from the dungeon, the player's cell and the minute.</summary>
        internal struct DungeonAmbush
        {
            internal ulong seed;
            internal long cx, cy, cz;
            internal MobileTypes enemy;
            internal bool found;
            internal Vector3 spot;          // world position of the floor
            internal int noAnchor, noFloor, blocked, unjoined;
        }

        /// <summary>
        /// A dungeon rest ambush: Daggerfall's ChooseRandomEnemy and a spot around the player's cell of the dungeon's
        /// space, drawn from the seed. The floor is found by a ray down from just above the cell (Daggerfall's dungeon
        /// faces point inward, so the ray passes through rock and stops on a floor), FoeSpawner's clearance test must
        /// pass, and a straight line from the cell's anchor to the spot must be clear. Several tries, as FoeSpawner.
        /// </summary>
        internal static DungeonAmbush DungeonEncounter(Transform space, Vector3 playerWorld, int map, float minDistance, uint minute)
        {
            DungeonAmbush a = new DungeonAmbush();
            Vector3 local = space.InverseTransformPoint(playerWorld);
            a.cx = (long)Mathf.Floor(local.x / CellMeters);
            a.cy = (long)Mathf.Floor(local.y / CellHeight);
            a.cz = (long)Mathf.Floor(local.z / CellMeters);
            a.seed = Hash(0x616d627573680000L, map, a.cx, a.cy, a.cz, minute);
            Vector3 anchor;
            if (!Anchor(space, a, out anchor))
            {
                a.noAnchor = 1;
                a.enemy = Seeded(a.seed, () => RandomEncounters.ChooseRandomEnemy(false));
                return a;
            }
            a = Seeded(a.seed, () =>
            {
                a.enemy = RandomEncounters.ChooseRandomEnemy(false);
                for (int i = 0; i < DungeonTries && !a.found; i++)
                {
                    float yaw = UnityEngine.Random.Range(0f, 360f) * Mathf.Deg2Rad;
                    float meters = RingDistance(minDistance);
                    Vector3 floor;
                    int result = OpenFloor(space, (a.cx + 0.5f) * CellMeters + Mathf.Sin(yaw) * meters, (a.cz + 0.5f) * CellMeters + Mathf.Cos(yaw) * meters,
                        a.cy, out floor);
                    if (result == 1)
                        a.noFloor++;
                    else if (result == 2)
                        a.blocked++;
                    else if (LineBlocked(anchor + space.up * StandHeight, floor + space.up * StandHeight))
                        a.unjoined++;
                    else
                    {
                        a.found = true;
                        a.spot = floor;
                    }
                }
                return a;
            });
            return a;
        }

        // The cell's anchor: the first open floor of a fixed 5 x 5 pattern of points in the cell, from the centre out.
        static bool Anchor(Transform space, DungeonAmbush a, out Vector3 anchor)
        {
            int[] order = { 0, 1, -1, 2, -2 };
            foreach (int i in order)
                foreach (int j in order)
                {
                    float x = (a.cx + 0.5f + i * 0.2f) * CellMeters, z = (a.cz + 0.5f + j * 0.2f) * CellMeters;
                    if (OpenFloor(space, x, z, a.cy, out anchor) == 0)
                        return true;
                }
            anchor = Vector3.zero;
            return false;
        }

        // 0: an open floor below this point of the dungeon's space near cell height cy; 1: no floor; 2: something in the way.
        static int OpenFloor(Transform space, float x, float z, long cy, out Vector3 floor)
        {
            Vector3 from = space.TransformPoint(new Vector3(x, (cy + 1) * CellHeight + RayStartAbove, z));
            floor = Vector3.zero;
            RaycastHit[] hits = Physics.RaycastAll(new Ray(from, -space.up), RayLength);
            float best = float.MaxValue;
            foreach (RaycastHit hit in hits)
                if (Fixed(hit.collider) && hit.distance < best)
                {
                    best = hit.distance;
                    floor = hit.point;
                }
            if (best == float.MaxValue)
                return 1;
            foreach (Collider c in Physics.OverlapSphere(floor + space.up * SeparationDistance, OverlapSphereRadius))
                if (Fixed(c))
                    return 2;
            return 0;
        }

        static bool LineBlocked(Vector3 from, Vector3 to)
        {
            Vector3 d = to - from;
            foreach (RaycastHit hit in Physics.RaycastAll(new Ray(from, d.normalized), d.magnitude))
                if (Fixed(hit.collider))
                    return true;
            return false;
        }

        // Only the dungeon's fixed geometry counts: solid mesh colliders that are not doors or action models (moving
        // walls, platforms). Doors, moved action models, Daggerfall's own enemies, the player, loot and triggers are play
        // history, so they never change where an ambush stands (a save and load must give the same spot).
        static bool Fixed(Collider c)
        {
            return c is MeshCollider && !c.isTrigger && !c.GetComponentInParent<DaggerfallActionDoor>() && !c.GetComponentInParent<DaggerfallAction>();
        }
    }
}
