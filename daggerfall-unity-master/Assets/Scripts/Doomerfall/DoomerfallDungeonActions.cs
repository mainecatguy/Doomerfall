// Doomerfall: Daggerfall's side of the dungeon action records it decides. Runs only in a bridge session.
//
// Doom runs each record's trigger and chain (tools/dungeon_converter/action_objects.zs). For a record of type 11 (show
// text), 12 (riddle) or 31 (set quest global) it reports the record (DFB_KIND_DUNGEON_ACTION), and Daggerfall runs its
// own DaggerfallAction function for it, as DoomerfallPassiveGuards.OnDoorWarning does for type 99. The text and riddle
// windows are ordinary Daggerfall windows, so the UI surface shows them in Doom like a quest's message. A riddle's chain
// waits in Doom: a right answer is sent back (DFB_KIND_ACTION_ANSWER) and Doom continues it. A wrong one only closes the
// box, as in Daggerfall. The quest global lives in Daggerfall's PlayerEntity.GlobalVars, so Daggerfall's save keeps it.

using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallDungeonActions
    {
        const uint ShowText = 11, Riddle = 12, SetGlobal = 31;

        static DoomerfallBridge bridge;

        internal static void Install(DoomerfallBridge owner)
        {
            bridge = owner;
        }

        internal static void OnAction(ref DfbDungeonAction a)
        {
            if (!GameManager.HasInstance || bridge == null)
                return;
            bridge.LogLine(string.Format("dungeon actions: record {0} type {1} index {2} axis {3} activation {4}", a.id, a.flag, a.index, a.axis, a.count));
            GameObject go = new GameObject("DoomerfallDungeonAction");
            try
            {
                DaggerfallAction action = go.AddComponent<DaggerfallAction>();
                action.Index = (int)a.index;
                action.ActionAxisRawValue = (int)a.axis;
                action.activationCount = (int)a.count;
                switch (a.flag)
                {
                    case ShowText:
                        DaggerfallAction.ShowText(go, action);
                        break;
                    case Riddle:
                        AskRiddle(go, action, a.id);
                        break;
                    case SetGlobal:
                        try
                        {
                            bool was = GameManager.Instance.PlayerEntity.GlobalVars.GetGlobalVar(action.ActionAxisRawValue);
                            DaggerfallAction.SetGlobalVar(go, action);
                            bridge.LogLine(string.Format("dungeon actions: quest global {0} set{1}", action.ActionAxisRawValue, was ? ", it was already set" : ""));
                        }
                        catch (System.Exception ex) // a global number Daggerfall does not have
                        {
                            bridge.LogLine("error: dungeon actions: quest global " + action.ActionAxisRawValue + ": " + ex.Message);
                        }
                        break;
                    default:
                        bridge.LogLine("dungeon actions: type " + a.flag + " is not Daggerfall's to run");
                        break;
                }
            }
            finally
            {
                Object.DestroyImmediate(go); // before its Start
            }
        }

        // DaggerfallAction.ShowTextWithInput builds the box and the answers. Its own handler would continue a chain this
        // stand-in does not have, so the box answers here and the chain continues in Doom.
        static void AskRiddle(GameObject go, DaggerfallAction action, ulong id)
        {
            DaggerfallAction.ShowTextWithInput(go, action);
            DaggerfallInputMessageBox box = DaggerfallUI.UIManager.TopWindow as DaggerfallInputMessageBox;
            string[] answers = action.type12_answers;
            if (box == null)
            {
                bridge.LogLine("error: dungeon actions: the riddle box did not open for record " + id);
                return;
            }
            box.OnGotUserInput -= action.UserInputHandler;
            box.OnGotUserInput += (sender, input) => Answered(id, answers, input);
        }

        static void Answered(ulong id, string[] answers, string input)
        {
            bool right = false;
            if (answers != null)
                foreach (string answer in answers)
                    right |= string.Compare(input, answer, true) == 0; // DaggerfallAction.UserInputHandler's test
            bridge.LogLine(string.Format("dungeon actions: record {0} answer \"{1}\" {2}", id, input, right ? "accepted" : "refused"));
            if (!right)
                return;
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_ACTION_ANSWER;
            e.tic = (uint)Time.frameCount;
            e.dungeonAction.id = id;
            e.dungeonAction.flag = Riddle;
            bridge.Send(ref e);
        }
    }
}
