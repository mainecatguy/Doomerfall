// Doomerfall: Daggerfall's random encounters as Doom packs. Runs only in a bridge session.
//
// Daggerfall still rolls its random encounters itself (PlayerEntity.IntermittentEnemySpawn: when one happens, and
// RandomEncounters.ChooseRandomEnemy: which enemy, at the area level through WorldLevel.Danger, never the player's).
// Instead of making a FoeSpawner, PlayerEntity hands each roll to Rolled. In a dungeon this finds a spot around the
// player's cell of the dungeon (DoomerfallEncounterSeeds, in Daggerfall's hidden copy of the dungeon) and adds an ambush
// to the dungeon's monster list (DoomerfallMonsters). Doom's mook planner turns it into a pack sized by the area level,
// seeded by the ambush's id like a dungeon placement, and every death is kept like any other mook's. Daggerfall then
// hears of the encounter as it always does (GameManager.RaiseOnEncounterEvent), which wakes a resting player.
//
// The enemy, the spot and the id all come from one seed: the dungeon, the 4 m cell and the game minute of the roll. The
// same rest in the same place at the same time is the same pack (gamedesign.md, randomness). Whether an encounter
// happens stays Daggerfall's own roll, with its odds, seeded from the dungeon and the minute (SeededRoll).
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

        /// <summary>Set only in a bridge session. PlayerEntity calls it for each random encounter Daggerfall rolls, with
        /// FoeSpawner's line of sight rule and minimum distance and the game minute of the roll.</summary>
        public static Action<bool, float, uint> Rolled;

        /// <summary>Set only in a bridge session. PlayerEntity runs its encounter roll for a game minute through it, so
        /// a dungeon's roll is seeded from the dungeon and the minute (DoomerfallEncounterSeeds.Roll).</summary>
        public static Func<uint, Func<uint, bool>, bool> SeededRoll;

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
            SeededRoll = DoomerfallEncounterSeeds.Roll;
        }

        void OnDestroy()
        {
            Rolled = null;
            SeededRoll = null;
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
            DoomerfallEncounterSeeds.DungeonAmbush ambush = DoomerfallEncounterSeeds.DungeonEncounter(space, game.PlayerObject.transform.position, map, minDistance, minute);
            ulong seed = ambush.seed;
            MobileTypes enemy = ambush.enemy;
            Vector3 spot = ambush.spot;
            if (enemy == MobileTypes.None || !ambush.found)
            {
                bridge.LogLine(string.Format("encounters: rolled at minute {0} in map {1} cell {2},{3},{4}, enemy {5}, no spot found (no anchor {6}, no floor {7}, blocked {8}, not joined {9}); nothing spawned",
                    minute, map, ambush.cx, ambush.cy, ambush.cz, enemy, ambush.noAnchor, ambush.noFloor, ambush.blocked, ambush.unjoined));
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
    }
}
