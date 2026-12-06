// Doomerfall: Daggerfall's random encounters as Doom packs. Runs only in a bridge session.
//
// Daggerfall still rolls its random encounters itself (PlayerEntity.IntermittentEnemySpawn: when one happens, and
// RandomEncounters.ChooseRandomEnemy: which enemy, at the area level through WorldLevel.Danger, never the player's).
// Instead of making a FoeSpawner, PlayerEntity hands each roll to Rolled. In a dungeon this finds a spot the way
// FoeSpawner does (a random direction from the player, in Daggerfall's hidden copy of the dungeon) and adds an ambush
// to the dungeon's monster list (DoomerfallMonsters). Doom's mook planner turns it into a pack sized by the area level,
// seeded by the ambush's id like a dungeon placement, and every death is kept like any other mook's. Daggerfall then
// hears of the encounter as it always does (GameManager.RaiseOnEncounterEvent), which wakes a resting player.
//
// The enemy, the spot and the id all come from one seed: the dungeon and the game minute of the roll. The same rest in
// the same dungeon at the same time is the same pack (gamedesign.md, randomness). Whether an encounter happens stays
// Daggerfall's own roll.
//
// Daggerfall rolls a dungeon rest ambush only while its enemy alert is up (FormulaHelper.RollRandomSpawn_Dungeon), and
// EnemySenses, which raises it, never runs in a bridge session. Doom stands in for it: while a monster hunts the player
// and can see them it sends DFB_KIND_ENEMY_ALERT, and the death of a monster that was hunting the player lowers the
// alert, as EnemyDeath does. Daggerfall's own rules (raised, lowered, eight hours to fade) are unchanged.
//
// Outdoors (a town street or the wilderness) DoomerfallHiddenWorld keeps Daggerfall's own spawn loop suppressed
// (RelaysHere); DoomerfallOutdoorPacks makes outdoor packs from the place and game time instead. A roll
// that arrives from anywhere else (a building) is logged and dropped.

using System;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallEncounters : MonoBehaviour
    {
        const float DoomPerDaggerfall = 0.75f;
        const float MaxDistance = 20f;          // FoeSpawner's default
        const int SpotTries = 64;

        /// <summary>Set only in a bridge session. PlayerEntity calls it for each random encounter Daggerfall rolls, with
        /// FoeSpawner's line of sight rule and minimum distance and the game minute of the roll.</summary>
        public static Action<bool, float, uint> Rolled;

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        DoomerfallMonsters monsters;
        DoomerfallOutdoorPacks outdoor;
        static DoomerfallBridge log;

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync, DoomerfallMonsters monsterList)
        {
            bridge = owner;
            sync = positionSync;
            monsters = monsterList;
            outdoor = GetComponent<DoomerfallOutdoorPacks>();
            log = owner;
            Rolled = OnRolled;
        }

        void OnDestroy()
        {
            Rolled = null;
            log = null;
        }

        /// <summary>A Doom monster hunts the player and can see them: EnemySenses' rule for Daggerfall's enemy alert.</summary>
        internal static void OnEnemyAlert()
        {
            if (!GameManager.HasInstance || GameManager.Instance.PlayerEntity == null)
                return;
            if (!GameManager.Instance.PlayerEntity.EnemyAlertActive && log != null)
                log.LogLine("encounters: enemy alert raised by a Doom monster hunting the player");
            GameManager.Instance.PlayerEntity.SetEnemyAlert(true);
        }

        /// <summary>A Doom monster died. As EnemyDeath: one that was hunting the player lowers the alert, and any others
        /// still hunting raise it again.</summary>
        internal static void OnMonsterDeath(uint flags)
        {
            if ((flags & Dfb.MONSTER_DEATH_HUNTING) == 0 || !GameManager.HasInstance || GameManager.Instance.PlayerEntity == null)
                return;
            if (GameManager.Instance.PlayerEntity.EnemyAlertActive && log != null)
                log.LogLine("encounters: enemy alert lowered, a monster hunting the player died");
            GameManager.Instance.PlayerEntity.SetEnemyAlert(false);
        }

        /// <summary>True where Daggerfall's random spawns reach Doom: inside a dungeon (encounters, here) or a building
        /// (guards, DoomerfallGuards). Elsewhere they stay suppressed.</summary>
        internal static bool RelaysHere(GameManager game)
        {
            return Rolled != null && game.PlayerEnterExit && game.PlayerEnterExit.IsPlayerInside;
        }

        void OnRolled(bool lineOfSightCheck, float minDistance, uint minute)
        {
            GameManager game = GameManager.Instance;
            if (outdoor && !game.PlayerEnterExit.IsPlayerInside)
            {
                bridge.LogLine("encounters: an outdoor roll at minute " + minute + " is not used; outdoor packs come from the place and game time");
                return;
            }
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            Transform space = peer.worldContext == Dfb.WORLD_DUNGEON ? sync.ItemSpace(ref peer) : null;
            if (!space || !game.PlayerEnterExit.IsPlayerInsideDungeon || game.PlayerGPS.CurrentLocation.MapTableData.MapId != peer.spaceTarget)
            {
                bridge.LogLine(string.Format("encounters: rolled at minute {0} in context {1}, not relayed (only dungeons and outdoors are)", minute, peer.worldContext));
                return;
            }
            int map = peer.spaceTarget;
            ulong seed = Seed(map, minute);

            // Daggerfall's own pick and spot, made from the seed. Unity's shared generator is put back afterwards.
            UnityEngine.Random.State saved = UnityEngine.Random.state;
            UnityEngine.Random.InitState(unchecked((int)(seed ^ (seed >> 32))));
            MobileTypes enemy;
            Vector3 spot;
            bool found;
            try
            {
                enemy = RandomEncounters.ChooseRandomEnemy(false);
                found = FindSpot(game.PlayerObject.transform, lineOfSightCheck, minDistance, out spot);
            }
            finally
            {
                UnityEngine.Random.state = saved;
            }
            if (enemy == MobileTypes.None || !found)
            {
                bridge.LogLine(string.Format("encounters: rolled at minute {0} in map {1}, enemy {2}, no spot found {3}; nothing spawned", minute, map, enemy, !found));
                return;
            }

            float units = DoomPerDaggerfall / MeshReader.GlobalScale;
            Vector3 local = space.InverseTransformPoint(spot);
            bool added = monsters.AddAmbush(seed, map, enemy, local.x * units, local.z * units, local.y * units);
            bridge.LogLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "encounters: ambush {0:x16} {1} at doom {2:F1},{3:F1},{4:F1} map {5} minute {6} area level {7} resting {8}{9}",
                seed, enemy, local.x * units, local.z * units, local.y * units, map, minute, WorldLevel.Danger, game.PlayerEntity.IsResting,
                added ? string.Empty : " (already known)"));
            game.RaiseOnEncounterEvent();
        }

        // The ambush's placement hash: the dungeon and the game minute of the roll.
        static ulong Seed(int map, uint minute)
        {
            ulong h = 14695981039346656037UL;
            foreach (long v in new long[] { 0x616d627573680000L, map, minute })
                for (int k = 0; k < 8; k++)
                {
                    h ^= (byte)(v >> (8 * k));
                    h *= 1099511628211UL;
                }
            h ^= h >> 32;
            h *= 0x9E3779B97F4A7C15UL;
            return h ^ (h >> 29);
        }

        // FoeSpawner.PlaceFoeFreely's test, tried in several directions at once: a ray from the player, a step back
        // from what it hits, floor below, and nothing in the way there.
        static bool FindSpot(Transform player, bool lineOfSightCheck, float minDistance, out Vector3 spot)
        {
            const float overlapSphereRadius = 0.65f;
            const float separationDistance = 1.25f;
            const float maxFloorDistance = 4f;
            for (int i = 0; i < SpotTries; i++)
            {
                float yaw = UnityEngine.Random.Range(0f, 360f);
                if (lineOfSightCheck)
                {
                    float angle = GameManager.Instance.MainCamera.fieldOfView + UnityEngine.Random.Range(0f, 4f);
                    yaw = UnityEngine.Random.Range(0f, 1f) > 0.5f ? -angle : angle;
                }
                Vector3 direction = player.TransformDirection(Quaternion.Euler(0, yaw, 0) * Vector3.forward).normalized;
                Vector3 point;
                RaycastHit hit;
                if (Physics.Raycast(new Ray(player.position, direction), out hit, MaxDistance))
                {
                    float cosNormal = Vector3.Dot(-direction, hit.normal.normalized);
                    if (cosNormal < 1e-6)
                        continue;
                    float separationForward = separationDistance / cosNormal;
                    float slack = hit.distance - separationForward - minDistance;
                    if (slack < 0f)
                        continue;
                    point = hit.point - direction * (separationForward + UnityEngine.Random.Range(0f, Mathf.Min(2f, slack)));
                }
                else
                    point = player.position + direction * UnityEngine.Random.Range(minDistance, MaxDistance);

                RaycastHit floor;
                if (!Physics.Raycast(new Ray(point, Vector3.down), out floor, maxFloorDistance))
                    continue;
                if (Physics.OverlapSphere(floor.point + Vector3.up * separationDistance, overlapSphereRadius).Length > 0)
                    continue;
                spot = floor.point;
                return true;
            }
            spot = Vector3.zero;
            return false;
        }
    }
}
