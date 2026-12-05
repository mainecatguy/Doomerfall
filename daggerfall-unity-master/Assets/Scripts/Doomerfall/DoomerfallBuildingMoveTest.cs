// Doomerfall test only.
// -dfbuildingmovetest: a quest move into a building with no start point, which no shipped quest sends (every
// 'teleport pc' goes to a dungeon). Once the player has stood in a building for 5 s, its place record is noted with the
// start point removed (NaN). Once Daggerfall and Doom are both outdoors (the harness walks out) for 5 s, that record
// goes through DoomerfallQuestStandIns.Follow, the same send and position-sync hold a quest's teleport uses. Doom should
// go in through the building's door to the door's landing, and the stand-ins should release the hold.

using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallBuildingMoveTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        DfbPlainLoad target;
        string where;
        int step;
        float since = -1;

        public void Init(DoomerfallBridge owner) { bridge = owner; }

        void Update()
        {
            if (step > 1 || !GameManager.HasInstance || !(DaggerfallUI.UIManager.TopWindow is DaggerfallHUD))
                return;
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            bool ready = step == 0 ? enter.IsPlayerInsideBuilding && enter.Interior && peer.worldContext == Dfb.WORLD_INTERIOR
                : !enter.IsPlayerInside && peer.worldContext == Dfb.WORLD_EXTERIOR;
            if (!ready)
            {
                since = -1;
                return;
            }
            if (since < 0)
                since = Time.unscaledTime;
            if (Time.unscaledTime - since < 5f)
                return;
            since = -1;
            if (step == 0)
            {
                target = DoomerfallPlainLoad.Place(out where);
                target.startX = target.startY = target.startZ = target.startYaw = float.NaN;
                bridge.LogLine(string.Format("buildingmovetest: noted {0}, start point removed", where));
            }
            else
            {
                bridge.LogLine("buildingmovetest: sending the quest move into the building with no start point");
                GetComponent<DoomerfallQuestStandIns>().Follow(target, where + " (test, no start point)");
            }
            step++;
        }
    }
}
