// Doomerfall: basic quest stand-ins (card "Basic quests C"), so quests Doom cannot play yet do not get stuck.
//
// - Teleport ('teleport pc', 'transfer pc inside'): Daggerfall moves its player as usual (TeleportPc). Its position
//   sync holds from the start of that move until Doom reports the new place, so Doom's old position cannot pull the
//   player back, and Doom is sent the new place (DFB_KIND_QUEST_MOVE, the plain load's place record). Doom goes there
//   as it goes to a plain save's place: travel to the location, then in through its door.
// - Named spell ('cast X spell do'): until Doom has player spells, the cast counts as soon as the task that holds it
//   runs. In the shipped quests that task is reached by a hit on the target (N0B40Y07), a Use on it (N0B00Y16), or
//   arriving at its place (N0B00Y08).
// - Calmed foe ('restrain foe', owner 2026-12-02/04, card "Quests full 3"): the pack stays in Doom. Doom is told it is
//   calm (DFB_KIND_FOE_CALM), so its members stand still with their AI off playing their idle animation, can be walked
//   through, are labelled "Calmed Spriggan (Punch to kill)" and take damage only from the player's punch
//   (zscript/DoomerfallCalm.zs). A punch kill is an ordinary kill. The player reads "You calmed Spriggan."
//   Foe.IsRestrained is in Daggerfall's quest save, and Doom is told again with every monster list and outdoor pack,
//   so the calm lasts through save, load and re-entry. 'unrestrain foe' undoes it.
// - The teleport ends with "You are transported." once Doom has arrived.
// - Quest items given to an outdoor ambush foe drop from the first leader that dies (DropOutdoorFoeItems).
// - Recall (Daggerfall's Teleport effect, goal magic 2) moves the player the same way: Teleport.cs calls SpellMoving and
//   SpellMoved around Daggerfall's own move to the anchor, and Doom follows as for a quest teleport. The hold ends only
//   on Doom's QUEST_MOVE_END, since Doom is often already in the anchor's area. Arrival says nothing, as in Daggerfall. A move Doom cannot finish tells the player and gives the anchor back, since the sync
//   returns the player to where Doom is (Daggerfall clears the anchor when it teleports).
//
// The static hooks are null outside a bridge session, so plain Daggerfall Unity is unchanged.

using System;
using System.Collections.Generic;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestStandIns : MonoBehaviour
    {
        const float SettleFrames = 2;
        // Outlasts Doom's own 180 s give-up (dd_questmove.cpp GiveUpNs, counted from when Doom gets the move), so Doom's
        // QUEST_MOVE_END normally ends the hold; this limit is only for a Doom that never answers. Settable by tests.
        internal static float HoldSeconds = 200f;
        // Owner's words (2026-12-01) and the product owner's teleport line (gamedesign/decisions, quest stand-ins).
        internal const string CalmedText = "You calmed {0}.", TeleportText = "You are transported.";

        // Decision (bugfix 2026-12-03, owner asleep): the player is told when a quest teleport could not be followed, and
        // where it left them. Doom's stage 1 means it never travelled (the player stays where they were); from stage 2
        // Doom has travelled to the destination's location and failed at its door, and both games stay there.
        internal const string TeleportFailedText = "Teleport failed. This shouldn't happen, please report a bug.";
        // Unity's Player.log holds the reason (written below with Debug.LogError); it sits in Application.persistentDataPath.
        internal static string TeleportLogText { get { return "Please upload the log file: " + System.IO.Path.Combine(Application.persistentDataPath, "Player.log").Replace('/', '\\'); } }
        internal const string TeleportShortText = "The teleport falls short. You are outside your destination.";

        // Decision (2026-12-04, owner asleep; engineering call): a failed move to a place travel cannot reach (its map pixel
        // is in no region of the travel map, as Mantellan Crux at pixel 1,1) is tried again after RetrySeconds, until it
        // arrives, because the quest has no other way there (S0000016 waits for FinishedMantellanCrux). The teleport action
        // is made incomplete again at once, so a save made while it waits keeps the retry. A failed move to a place travel
        // can reach is not retried: every shipped quest of that kind still finishes without it (notes 20261204-021647).
        const float RetrySeconds = 20f;

        public static Action<Quest> Moving;
        public static Action<Quest, IQuestAction> Moved;
        public static Func<IQuestAction, bool> RetryWait; // true while this failed teleport action waits to be tried again
        public static Action<uint, uint> MoveEnded;   // DFB_KIND_QUEST_MOVE_END: outcome, stage
        public static Func<Quest, Symbol, bool> CastCounts;
        public static Action SpellMoving, SpellMoved;   // Recall (Teleport.cs)

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        Quest movingQuest;
        IQuestAction movingAction;
        bool spellMove;
        PlayerPositionData_v1 spellAnchor;   // the anchor a Recall used, given back if Doom cannot follow
        bool offTravelMap;
        float retryAt = -1;
        ActionTemplate retryAction;   // the failed teleport waiting for retryAt; other teleports are never held
        DfbPlainLoad retryPlace;
        Quest retryQuest, retried;
        DfbPlainLoad place;
        int sendIn = -1;
        float holdUntil;

        /// <summary>
        /// Item given to an ambush foe ('give item X to _foe_') whose leader died outdoors: the leader drops the quest
        /// items where it fell, in a dropped pile like any other (listed to Doom by DoomerfallItemsOutdoor, kept by
        /// DoomerfallPiles). Daggerfall gives every wave of a foe a copy; here only the first leader to die drops them,
        /// so a later wave brings none (owner, 2026-12-01). worldX/Z: Doom's spot in world units, 0 if it sent none.
        /// Returns true (the death's drop is settled; outdoor leaders roll no table loot yet).
        /// </summary>
        /// <summary>
        /// Indoors and in dungeons the same rule: of all the waves and members of a quest foe, only the first leader whose
        /// drop is rolled carries the quest items Daggerfall gave the foe; later ones carry no copy (owner, 2026-12-03).
        /// Shares the outdoor count, so one copy drops wherever the foe dies. Returns the items this leader carries, or null.
        /// </summary>
        internal static DaggerfallUnityItem[] QuestItemsOnce(Foe foe, DaggerfallUnityItem[] items, Dictionary<string, int> dropped)
        {
            if (items == null || items.Length == 0 || foe.ParentQuest == null)
                return items;
            string key = foe.ParentQuest.UID + ":" + foe.Symbol.Name;
            int already;
            dropped.TryGetValue(key, out already);
            if (already >= items.Length)
                return null;
            dropped[key] = items.Length;
            if (already == 0)
                return items;
            DaggerfallUnityItem[] rest = new DaggerfallUnityItem[items.Length - already];
            Array.Copy(items, already, rest, 0, rest.Length);
            return rest;
        }

        internal static bool DropOutdoorFoeItems(DoomerfallBridge bridge, Foe foe, Dictionary<string, int> dropped, double worldX, double worldZ)
        {
            DaggerfallUnityItem[] items = foe.GetClonedItemQueue();
            if (items == null)
                return true;
            string key = foe.ParentQuest.UID + ":" + foe.Symbol.Name;
            int already;
            dropped.TryGetValue(key, out already);
            GameManager game = GameManager.Instance;
            if (already >= items.Length || !game.StreamingTarget || game.IsPlayerInside)
            {
                bridge.LogLine(string.Format("quest stand-in: {0}'s foe {1} leader died outdoors carrying no copy ({2} of {3} quest items already dropped)", foe.ParentQuest.QuestName, foe.Symbol.Name, already, items.Length));
                return true;
            }
            if (worldX == 0 && worldZ == 0)
            {
                worldX = game.PlayerGPS.WorldX;
                worldZ = game.PlayerGPS.WorldZ;
            }
            // Daggerfall's ground is hidden and unused; Doom puts the pile on its own floor. The height is the player's feet.
            Transform player = game.PlayerObject.transform;
            CharacterController controller = player.GetComponent<CharacterController>();
            float feet = player.position.y - (controller ? controller.height / 2 : 0);
            Vector3 at = DoomerfallPiles.SceneOf(game, worldX, worldZ, (feet - game.StreamingWorld.WorldCompensation.y) / MeshReader.GlobalScale);
            int[] icons = DaggerfallLootDataTables.randomTreasureIconIndices;
            ulong loadId = DaggerfallUnity.NextUID;
            DaggerfallLoot loot = GameObjectHelper.CreateLootContainer(LootContainerTypes.DroppedLoot, InventoryContainerImages.Chest, at, game.StreamingTarget.transform,
                DaggerfallLootDataTables.randomTreasureArchive, icons[(int)(loadId % (ulong)icons.Length)], loadId);
            loot.LoadID = loadId;
            loot.customDrop = true;     // as GameObjectHelper.CreateDroppedLootContainer: the outdoor record keeps it
            loot.WorldContext = WorldContext.Exterior;
            for (int i = already; i < items.Length; i++)
                loot.Items.AddItem(items[i]);
            game.StreamingWorld.TrackLooseObject(loot.gameObject, true);
            dropped[key] = items.Length;
            bridge.LogLine(string.Format("quest stand-in: {0}'s foe {1} leader dropped {2} quest item(s) ({3}) at world {4:F0},{5:F0}, pile {6:x}",
                foe.ParentQuest.QuestName, foe.Symbol.Name, items.Length - already, items[already].LongName, worldX, worldZ, loadId));
            return true;
        }

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            bridge = owner;
            sync = positionSync;
            Moving = OnMoving;
            Moved = OnMoved;
            MoveEnded = OnMoveEnded;
            CastCounts = OnCast;
            RetryWait = OnRetryWait;
            SpellMoving = OnSpellMoving;
            SpellMoved = OnSpellMoved;
            Serialization.SaveLoadManager.OnLoad += OnGameLoaded;
        }

        // A loaded game has its own quest actions; a wait from the game before it must not carry over.
        void OnGameLoaded(Serialization.SaveData_v1 data)
        {
            retryAction = null;
            retryAt = -1;
            retried = null;
            // Any move under way belongs to the game being left (Doom drops its side when it restores, dd_questmove.cpp
            // DD_QuestMoveDropForLoad). A quest's teleport is dropped as a Recall is: the loaded game keeps its own place
            // and anchor, and the position sync follows Doom's restored place again.
            sendIn = -1;
            if (sync.QuestMoveHold)
                Release(spellMove ? "a game was loaded during the Recall, which is dropped" : "a game was loaded during the quest's teleport, which is dropped");
        }

        bool OnRetryWait(IQuestAction action)
        {
            if (retryAction == null || action != retryAction)
                return false;
            if (Time.unscaledTime < retryAt)
                return true;
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            retryAction = null;
            retryAt = -1;
            DfbPlainLoad held = place;
            place = retryPlace;
            bool there = Arrived(ref peer);
            place = held;
            if (!there)
            {
                retried = retryQuest;
                return false;   // run the teleport again (OnMoving logs it)
            }
            // Doom got there after all (it was still on its way when the hold ran out): nothing to try again.
            ((ActionTemplate)action).IsComplete = true;
            bridge.LogLine("quest move: Doom reached the place after the hold ended, so the teleport is not tried again");
            return true;
        }

        void OnDestroy()
        {
            Serialization.SaveLoadManager.OnLoad -= OnGameLoaded;
            Moving = null;
            Moved = null;
            RetryWait = null;
            MoveEnded = null;
            CastCounts = null;
            SpellMoving = null;
            SpellMoved = null;
        }

        void OnSpellMoving()
        {
            movingQuest = null;
            movingAction = null;
            spellMove = true;
            spellAnchor = GameManager.Instance.PlayerEntity.AnchorPosition;
            sendIn = -1;
            sync.QuestMoveHold = true;
            holdUntil = Time.unscaledTime + HoldSeconds;
            bridge.LogLine("spell move: Recall teleports the player to the anchor, position sync held");
        }

        void OnSpellMoved()
        {
            movingQuest = null;
            movingAction = null;
            spellMove = true;
            sync.QuestMoveHold = true;
            sendIn = (int)SettleFrames;
            holdUntil = Time.unscaledTime + HoldSeconds;
        }

        bool OnCast(Quest quest, Symbol task)
        {
            bridge.LogLine(string.Format("quest stand-in: {0} counts its 'cast ... spell do {1}' as cast", quest.QuestName, task.Name));
            return true;
        }

        void OnMoving(Quest quest)
        {
            spellMove = false;
            if (retried == quest)
                bridge.LogLine("quest move: " + quest.QuestName + " tries its failed teleport again");
            retried = null;
            movingQuest = quest;
            movingAction = null;
            sendIn = -1;
            sync.QuestMoveHold = true;
            holdUntil = Time.unscaledTime + HoldSeconds;
            bridge.LogLine("quest move: " + quest.QuestName + " teleports the player, position sync held");
        }

        void OnMoved(Quest quest, IQuestAction action)
        {
            spellMove = false;
            movingQuest = quest;
            movingAction = action;
            sync.QuestMoveHold = true;
            sendIn = (int)SettleFrames;
            holdUntil = Time.unscaledTime + HoldSeconds;
        }

        void Update()
        {
            if (!sync.QuestMoveHold)
                return;
            if (sendIn > 0)
            {
                sendIn--;
                return;
            }
            if (sendIn == 0)
            {
                sendIn = -1;
                string where;
                DfbPlainLoad now = DoomerfallPlainLoad.Place(out where);
                Follow(now, where);
                return;
            }
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            // A Recall often goes to the area Doom is already in (the same dungeon, building or pixel), where the area
            // matches before Doom has moved, so it ends only on Doom's QUEST_MOVE_END (or the time limit).
            if (!spellMove && place.context != Dfb.WORLD_NONE && Arrived(ref peer))
            {
                Release(string.Format("Doom arrived (area {0}, target {1}, pixel {2},{3})", peer.worldContext, peer.spaceTarget, peer.mapPixelX, peer.mapPixelY));
                return;
            }
            if (Time.unscaledTime > holdUntil)
            {
                // Doom never answered. Tell the player by where Doom is: at the place's location (short) or not (fails).
                var pixel = DaggerfallConnect.Arena2.MapsFile.WorldCoordToMapPixel((int)place.worldX, (int)place.worldZ);
                bool atLocation = peer.mapPixelX == pixel.X && peer.mapPixelY == pixel.Y;
                Failed(atLocation ? 2u : 1u, "error: Doom did not reach the quest's place in " + HoldSeconds + " s, following Doom again");
            }
        }

        // Sends Doom the place a quest moved the player to and holds the position sync until Doom reports it.
        internal void Follow(DfbPlainLoad target, string where)
        {
            sync.QuestMoveHold = true;
            holdUntil = Time.unscaledTime + HoldSeconds;
            sendIn = -1;
            place = target;
            offTravelMap = OffTravelMap(place.worldX, place.worldZ);
            var e = new DfbEvent { kind = Dfb.KIND_QUEST_MOVE, tic = (uint)Time.frameCount, plainLoad = place };
            bridge.Send(ref e);
            bridge.LogLine(string.Format("quest move: {0} put the player in {1}, world {2},{3} yaw {4:F0}, space start {5:F1},{6:F1},{7:F1} yaw {8:F0}{9}; Doom follows",
                movingQuest != null ? movingQuest.QuestName : spellMove ? "Recall" : "a quest", where, place.worldX, place.worldZ, place.yawDegrees, place.startX, place.startY, place.startZ, place.startYaw,
                offTravelMap ? ", off the travel map" : ""));
        }

        // Doom finished following the move. Ends the hold at once; a failure tells the player, and the sync follows Doom
        // again (Doom sent its side of the door just before, so Daggerfall leaves the quest's place).
        void OnMoveEnded(uint outcome, uint stage)
        {
            if (!sync.QuestMoveHold || sendIn >= 0)
            {
                bridge.LogLine("quest move: ignored Doom's end of a move (outcome " + outcome + ", stage " + stage + "), no move held");
                return;
            }
            if (outcome == Dfb.QUEST_MOVE_ARRIVED)
            {
                Release("Doom arrived (reported at stage " + stage + ")");
                return;
            }
            Failed(stage, "error: Doom could not reach the quest's place (stage " + stage + "), following Doom again");
        }

        // A move that did not arrive, whether Doom reported it or the hold ran out: the player is told, the sync follows
        // Doom again, and a teleport to a place off the travel map is armed to run again after RetrySeconds.
        void Failed(uint stage, string why)
        {
            if (movingQuest != null || spellMove)
            {
                DaggerfallUI.AddHUDText(stage <= 1 ? TeleportFailedText : TeleportShortText);
                bridge.LogLine("quest move: told the player \"" + (stage <= 1 ? TeleportFailedText : TeleportShortText) + "\"");
                if (stage <= 1)
                {
                    Debug.LogError("[doomerfall] quest teleport failed at stage " + stage + ": " + why);
                    DaggerfallUI.AddHUDText(TeleportLogText);
                    bridge.LogLine("quest move: told the player \"" + TeleportLogText + "\"");
                }
            }
            if (spellMove && spellAnchor != null && GameManager.Instance.PlayerEntity.AnchorPosition == null)
            {
                GameManager.Instance.PlayerEntity.AnchorPosition = spellAnchor;
                bridge.LogLine("spell move: Doom could not follow, the anchor is kept");
            }
            ActionTemplate retry = offTravelMap && movingQuest != null && !movingQuest.QuestComplete ? movingAction as ActionTemplate : null;
            Quest quest = movingQuest;
            DfbPlainLoad failedPlace = place;
            Release(why);
            if (retry == null)
                return;
            retry.IsComplete = false;   // the quest's teleport runs again, once RetryWait lets it
            retryAction = retry;
            retryQuest = quest;
            retryPlace = failedPlace;
            retryAt = Time.unscaledTime + RetrySeconds;
            bridge.LogLine("quest move: the place is off the travel map, so the teleport is tried again in " + RetrySeconds + " s");
        }

        // True when no region of the travel map holds the place's map pixel, so the player cannot travel there.
        static bool OffTravelMap(double worldX, double worldZ)
        {
            var pixel = DaggerfallConnect.Arena2.MapsFile.WorldCoordToMapPixel((int)worldX, (int)worldZ);
            var reader = DaggerfallUnity.Instance.ContentReader.MapFileReader;
            int region = reader.GetPoliticIndex(pixel.X, pixel.Y) - 128;
            return region < 0 || region >= reader.RegionCount;
        }

        bool Arrived(ref DfbUzState peer)
        {
            if (peer.worldContext != place.context)
                return false;
            if (place.context == Dfb.WORLD_DUNGEON)
                return peer.spaceTarget == place.dungeonMapId;
            if (place.context == Dfb.WORLD_EXTERIOR)
            {
                var pixel = DaggerfallConnect.Arena2.MapsFile.WorldCoordToMapPixel((int)place.worldX, (int)place.worldZ);
                return peer.mapPixelX == pixel.X && peer.mapPixelY == pixel.Y;
            }
            return true;
        }

        // Foes Doom has been sent while not calmed. When one turns calm ('restrain foe'), the player is told once. A foe
        // already calm when listed (after a load) says nothing.
        static readonly HashSet<Foe> uncalmed = new HashSet<Foe>();
        // What Doom was last told about each listed leader id: true calm, false no longer calm. Cleared whenever Doom is
        // sent a monster list or an outdoor pack (ResendCalm), so every calmed pack is told again.
        static readonly Dictionary<ulong, bool> told = new Dictionary<ulong, bool>();
        // Leader ids Doom has been told are calm and not yet told otherwise. Not cleared by ResendCalm: Doom keeps a
        // calm until it is released (or a load clears it), so an 'unrestrain foe' after a resend must still be sent.
        static readonly HashSet<ulong> calmInDoom = new HashSet<ulong>();

        internal static void ResendCalm()
        {
            told.Clear();
        }

        internal static void WatchCalm(DoomerfallBridge bridge, Dictionary<ulong, Foe> listed)
        {
            foreach (KeyValuePair<ulong, Foe> entry in listed)
            {
                Foe foe = entry.Value;
                bool calm = foe.IsRestrained, was;
                bool known = told.TryGetValue(entry.Key, out was);
                // Released ('unrestrain foe') while Doom still calms it, even if a resend cleared what was told.
                bool release = !calm && calmInDoom.Remove(entry.Key);
                if (calm)
                    calmInDoom.Add(entry.Key);
                if (!release && !(calm && !(known && was)))
                {
                    if (!calm)
                        uncalmed.Add(foe);
                    continue;
                }
                told[entry.Key] = calm;
                string name = EnemyName(foe);
                SendCalm(bridge, entry.Key, calm, name);
                if (!calm)
                    uncalmed.Add(foe);
                else if (uncalmed.Remove(foe))
                {
                    DaggerfallUI.AddHUDText(string.Format(CalmedText, name));
                    bridge.LogLine(string.Format("quest: {0}'s foe {1} calmed", foe.ParentQuest.QuestName, foe.Symbol.Name));
                }
            }
        }

        // Daggerfall's name for the foe's enemy type ("Spriggan"), as its quest text names it (Foe.SetFoeName).
        static string EnemyName(Foe foe)
        {
            MobileEnemy enemy;
            return EnemyBasics.GetEnemy(foe.FoeType, out enemy) ? TextManager.Instance.GetLocalizedEnemyName(enemy.ID) : foe.FoeType.ToString();
        }

        static void SendCalm(DoomerfallBridge bridge, ulong id, bool calm, string name)
        {
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_FOE_CALM;
            e.tic = (uint)Time.frameCount;
            e.foeCalm.id = id;
            e.foeCalm.calm = calm ? 1u : 0u;
            byte[] bytes = System.Text.Encoding.UTF8.GetBytes(name);
            int count = Math.Min(bytes.Length, 35);
            while (count > 0 && count < bytes.Length && (bytes[count] & 0xC0) == 0x80)
                count--;    // never cut a character in half
            e.foeCalm.SetName(bytes, count);
            bridge.Send(ref e);
            bridge.LogLine(string.Format("monsters: foe {0:x16} {1} ({2})", id, calm ? "calm" : "no longer calm", name));
        }

        void Release(string why)
        {
            if (movingQuest != null && why.StartsWith("Doom arrived"))
                DaggerfallUI.AddHUDText(TeleportText);
            sync.QuestMoveHold = false;
            place = default(DfbPlainLoad);
            movingQuest = null;
            movingAction = null;
            spellMove = false;
            spellAnchor = null;
            bridge.LogLine("quest move: position sync released, " + why);
        }
    }
}
