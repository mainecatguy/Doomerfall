// Doomerfall: basic quest stand-ins (card "Basic quests C"), so quests Doom cannot play yet do not get stuck.
//
// - Teleport ('teleport pc', 'transfer pc inside'): Daggerfall moves its player as usual (TeleportPc). Its position
//   sync holds from the start of that move until Doom reports the new place, so Doom's old position cannot pull the
//   player back, and Doom is sent the new place (DFB_KIND_QUEST_MOVE, the plain load's place record). Doom goes there
//   as it goes to a plain save's place: travel to the location, then in through its door.
// - Named spell ('cast X spell do'): until Doom has player spells, the cast counts as soon as the task that holds it
//   runs. In the shipped quests that task is reached by a hit on the target (N0B40Y07), a Use on it (N0B00Y16), or
//   arriving at its place (N0B00Y08).
// - Calmed foe ('restrain foe'): DoomerfallMonsters treats a restrained foe as removed (DFB_MONSTER_GONE), so its pack
//   leaves Doom with no kill counted. Foe.IsRestrained is in Daggerfall's quest save, so it does not come back.
//
// The static hooks are null outside a bridge session, so plain Daggerfall Unity is unchanged.

using System;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestStandIns : MonoBehaviour
    {
        const float SettleFrames = 2, HoldSeconds = 180f; // as a New Game's longest dungeon conversion

        public static Action<Quest> Moving, Moved;
        public static Func<Quest, Symbol, bool> CastCounts;

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        Quest movingQuest;
        DfbPlainLoad place;
        int sendIn = -1;
        float holdUntil;

        /// <summary>
        /// Item given to an ambush foe ('give item X to _foe_') that died outdoors, where Doom's ambush is one Imp and
        /// there are no drop piles: the quest items go straight to the player's inventory with a HUD line each, so
        /// quests that need the item back do not get stuck. Returns true (the death's drop is settled).
        /// </summary>
        internal static bool TakeOutdoorFoeItems(DoomerfallBridge bridge, Foe foe)
        {
            DaggerfallWorkshop.Game.Items.DaggerfallUnityItem[] items = foe.GetClonedItemQueue();
            if (items == null)
                return true;
            foreach (DaggerfallWorkshop.Game.Items.DaggerfallUnityItem item in items)
            {
                GameManager.Instance.PlayerEntity.Items.AddItem(item);
                DaggerfallUI.AddHUDText(string.Format("You take {0}.", item.LongName));
                bridge.LogLine(string.Format("quest stand-in: {0}'s {1} taken from the outdoor ambush foe {2}", foe.ParentQuest.QuestName, item.LongName, foe.Symbol.Name));
            }
            return true;
        }

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            bridge = owner;
            sync = positionSync;
            Moving = OnMoving;
            Moved = OnMoved;
            CastCounts = OnCast;
        }

        void OnDestroy()
        {
            Moving = Moved = null;
            CastCounts = null;
        }

        bool OnCast(Quest quest, Symbol task)
        {
            bridge.LogLine(string.Format("quest stand-in: {0} counts its 'cast ... spell do {1}' as cast", quest.QuestName, task.Name));
            return true;
        }

        void OnMoving(Quest quest)
        {
            movingQuest = quest;
            sendIn = -1;
            sync.QuestMoveHold = true;
            holdUntil = Time.unscaledTime + HoldSeconds;
            bridge.LogLine("quest move: " + quest.QuestName + " teleports the player, position sync held");
        }

        void OnMoved(Quest quest)
        {
            movingQuest = quest;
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
                place = DoomerfallPlainLoad.Place(out where);
                var e = new DfbEvent { kind = Dfb.KIND_QUEST_MOVE, tic = (uint)Time.frameCount, plainLoad = place };
                bridge.Send(ref e);
                bridge.LogLine(string.Format("quest move: {0} put the player in {1}, world {2},{3} yaw {4:F0}, space start {5:F1},{6:F1},{7:F1} yaw {8:F0}; Doom follows",
                    movingQuest != null ? movingQuest.QuestName : "a quest", where, place.worldX, place.worldZ, place.yawDegrees, place.startX, place.startY, place.startZ, place.startYaw));
                return;
            }
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            if (place.context != Dfb.WORLD_NONE && Arrived(ref peer))
            {
                Release(string.Format("Doom arrived (area {0}, target {1}, pixel {2},{3})", peer.worldContext, peer.spaceTarget, peer.mapPixelX, peer.mapPixelY));
                return;
            }
            if (Time.unscaledTime > holdUntil)
                Release("error: Doom did not reach the quest's place in " + HoldSeconds + " s, following Doom again");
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

        void Release(string why)
        {
            sync.QuestMoveHold = false;
            place = default(DfbPlainLoad);
            movingQuest = null;
            bridge.LogLine("quest move: position sync released, " + why);
        }
    }
}
