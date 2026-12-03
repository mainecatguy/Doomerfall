// Test only (tools/dungeon_actions/run_paired.py): -dfactiontest <answer>,<answer>,... <global>,<global>,...
// While Doom shows a Daggerfall menu: a riddle box gets the next answer typed through Doom's forwarded input (one
// character a frame, then Return), and a plain message box is closed after a moment. Logs the listed quest globals
// whenever one changes, also right after a load. Does nothing without the flag.

using System;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallDungeonActionsTest : MonoBehaviour
    {
        const float Wait = 1.5f;

        DoomerfallBridge bridge;
        string[] answers;
        int[] globals;
        int nextAnswer = 0;
        string seen = "";
        object lastTop;
        float since;
        bool typed;
        int returnAt = -1;

        internal static void Attach(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfactiontest");
            if (at < 0 || at + 2 >= args.Length)
                return;
            var test = owner.gameObject.AddComponent<DoomerfallDungeonActionsTest>();
            test.bridge = owner;
            test.answers = args[at + 1].Split(',');
            test.globals = Array.ConvertAll(args[at + 2].Split(','), int.Parse);
        }

        void Update()
        {
            if (!GameManager.HasInstance || DaggerfallUI.Instance == null)
                return;
            string now = "";
            try
            {
                foreach (int g in globals)
                    now += g + "=" + (GameManager.Instance.PlayerEntity.GlobalVars.GetGlobalVar(g) ? 1 : 0) + " ";
            }
            catch (System.Collections.Generic.KeyNotFoundException)
            {
                now = seen; // the globals are not set up yet
            }
            if (now != seen)
            {
                seen = now;
                bridge.LogLine("actiontest: globals " + now);
            }

            object top = DaggerfallUI.UIManager.TopWindow;
            if (top != lastTop)
            {
                lastTop = top;
                since = Time.unscaledTime;
                typed = false;
            }
            if (returnAt >= 0 && Time.frameCount >= returnAt && DoomerfallInput.Active)
            {
                long at = DateTime.UtcNow.Ticks * 100;
                DoomerfallInput.Enqueue(Dfb.UI_INPUT_KEY_DOWN, 0x0D, 0, at); // VK_RETURN, once the characters are in
                DoomerfallInput.Enqueue(Dfb.UI_INPUT_KEY_UP, 0x0D, 0, at);
                returnAt = -1;
            }
            if (!DoomerfallInput.Active || Time.unscaledTime - since < Wait || typed)
                return;
            if (top is DaggerfallInputMessageBox && nextAnswer < answers.Length)
            {
                string answer = answers[nextAnswer++];
                long ns = DateTime.UtcNow.Ticks * 100;
                foreach (char c in answer)
                    DoomerfallInput.Enqueue(Dfb.UI_INPUT_CHAR, c, 0, ns);
                returnAt = Time.frameCount + answer.Length + 3; // one character a frame
                typed = true;
                bridge.LogLine("actiontest: typed \"" + answer + "\" into the riddle box");
            }
            else if (top is DaggerfallMessageBox)
            {
                typed = true;
                bridge.LogLine("actiontest: message box shown in Doom, closing it");
                ((DaggerfallMessageBox)top).CloseWindow();
            }
        }
    }
}
