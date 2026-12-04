// Doomerfall test only (-dfownwindowtest, with -dfsynctest; tools/own_window/own_window.py): once in play at the HUD,
// Daggerfall opens windows by itself, as quests, guilds and level-ups do, and logs for each whether Doom showed it
// (DFB_KIND_UI_ASK), closed it unseen, or neither. Shown windows are closed after a moment, as a player would.
// The last window opens the moment Daggerfall follows Doom through a door, while Doom is still loading the place.

using System;
using System.Collections;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Guilds;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallOwnWindowTest : MonoBehaviour
    {
        const float SettleSeconds = 2f, HoldSeconds = 1f, ShowWaitSeconds = 12f, DoorWaitSeconds = 60f;

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        StaticNPC npc;
        int shown, unseen, kept, failed;

        internal static void Attach(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfownwindowtest") < 0)
                return;
            var test = owner.gameObject.AddComponent<DoomerfallOwnWindowTest>();
            test.bridge = owner;
            test.sync = positionSync;
            test.StartCoroutine(test.Run());
        }

        static IUserInterfaceManager Ui { get { return DaggerfallUI.UIManager; } }
        static bool AtHud { get { return Ui.TopWindow == null || Ui.TopWindow is DaggerfallHUD; } }

        void Log(string text) { bridge.LogLine("ownwin: " + text); }

        IEnumerator Quiet()
        {
            float since = 0;
            while (since < SettleSeconds)
            {
                bool quiet = sync.InGame && sync.Phase == Dfb.DF_PHASE_PLAY && AtHud && !DoomerfallUi.MenuOpen;
                since = quiet ? since + Time.unscaledDeltaTime : 0;
                yield return null;
            }
        }

        IEnumerator Run()
        {
            yield return Quiet();
            var host = new GameObject("DoomerfallOwnWindowTestNpc");
            npc = host.AddComponent<StaticNPC>();
            npc.SetLayoutData(12345, Genders.Female, (int)GuildNpcServices.MG_Quests);
            Log("start, outdoors " + !GameManager.Instance.PlayerEnterExit.IsPlayerInside);

            yield return Show("quest message", () => Message("A quest message, as a quest's say action shows it.", false));
            yield return Show("yes/no prompt", () => Message("Enter this private house? (as Daggerfall's yes/no prompts)", true));
            yield return Show("guild window", () => Ui.PushWindow(new DaggerfallGuildServicePopupWindow(Ui, npc, FactionFile.GuildGroups.MagesGuild, 40)));
            yield return Show("quest offer", () => Ui.PushWindow(new DaggerfallQuestOfferWindow(Ui, npc.Data, FactionFile.SocialGroups.Merchants, false)));
            yield return LevelUp();
            yield return Chain();

            // Doom's harness walks through a house door. The window opens the moment Daggerfall is inside.
            Log("waiting for the door");
            float until = Time.unscaledTime + DoorWaitSeconds;
            while (!GameManager.Instance.PlayerEnterExit.IsPlayerInside && Time.unscaledTime < until)
                yield return null;
            if (GameManager.Instance.PlayerEnterExit.IsPlayerInside)
                yield return Show("message at a door", () => Message("A window opened while Doom loads the place behind the door.", false), false);
            else
                Log("FAIL the door was never used");

            Log(string.Format("done shown {0} unseen {1} kept {2} failed {3}", shown, unseen, kept, failed));
            Destroy(host);
        }

        static int StatSum(PlayerEntity player)
        {
            int sum = 0;
            for (int i = 0; i < 8; i++)
                sum += player.Stats.GetPermanentStatValue(i);
            return sum;
        }

        // A real level-up: the sheet raises the level and offers bonus points, which only its own Exit applies. Doom
        // shows it, or (no shared game) Daggerfall keeps it open with the points still to spend; never closes it.
        IEnumerator LevelUp()
        {
            yield return Quiet();
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            int level = player.Level, stats = StatSum(player), keptBefore = DoomerfallUi.KeptSheets;
            float start = Time.unscaledTime;
            player.ReadyToLevelUp = true;
            Ui.PushWindow(UIWindowFactory.GetInstance(UIWindowType.CharacterSheet, Ui));
            yield return null;
            IUserInterfaceWindow sheet = Ui.TopWindow;
            while (!DoomerfallUi.OwnWindowShown && DoomerfallUi.KeptSheets == keptBefore && !AtHud && Time.unscaledTime - start < ShowWaitSeconds)
                yield return null;
            bool open = Ui.TopWindow == sheet && sheet is DaggerfallCharacterSheetWindow;
            bool pending = player.Level == level + 1 && StatSum(player) == stats && !player.ReadyToLevelUp && open;
            string state = string.Format("level {0}->{1}, permanent stats {2}->{3}, ready {4}, sheet open {5}, after {6:F0} ms",
                level, player.Level, stats, StatSum(player), player.ReadyToLevelUp, open, (Time.unscaledTime - start) * 1000);
            if (DoomerfallUi.OwnWindowShown && pending)
            {
                Log("shown level-up sheet, " + state);
                shown++;
            }
            else if (DoomerfallUi.KeptSheets > keptBefore && pending)
            {
                Log("kept level-up sheet, points still to spend, " + state);
                kept++;
            }
            else
            {
                Log("FAIL level-up sheet, " + state);
                failed++;
            }
            yield return new WaitForSecondsRealtime(HoldSeconds);
            Log("the test closes the sheet itself (test only: its unspent points are dropped)");
            DaggerfallUI.Instance.PopToHUD();
            while (DoomerfallUi.MenuOpen)
                yield return null;
        }

        static void Message(string text, bool yesNo)
        {
            var box = new DaggerfallMessageBox(Ui, yesNo ? DaggerfallMessageBox.CommonMessageBoxButtons.YesNo : DaggerfallMessageBox.CommonMessageBoxButtons.Nothing, text);
            box.ClickAnywhereToClose = !yesNo;
            box.Show();
        }

        IEnumerator Show(string name, Action open, bool settle = true, bool closeTopOnly = false)
        {
            if (settle)
                yield return Quiet();
            float start = Time.unscaledTime;
            open();
            yield return null;
            string type = AtHud ? "none" : Ui.TopWindow.GetType().Name;
            while (!DoomerfallUi.OwnWindowShown && !AtHud && Time.unscaledTime - start < ShowWaitSeconds)
                yield return null;
            if (DoomerfallUi.OwnWindowShown)
            {
                Log(string.Format("shown {0} ({1}) after {2:F0} ms", name, type, (Time.unscaledTime - start) * 1000));
                shown++;
                yield return new WaitForSecondsRealtime(HoldSeconds);
                if (closeTopOnly)
                {
                    ((UserInterfaceWindow)Ui.TopWindow).CloseWindow();
                    yield break;
                }
                DaggerfallUI.Instance.PopToHUD();
            }
            else if (AtHud)
            {
                Log(string.Format("closed unseen {0} ({1}) after {2:F0} ms", name, type, (Time.unscaledTime - start) * 1000));
                unseen++;
            }
            else
            {
                Log(string.Format("FAIL {0} ({1}) not shown and not closed after {2:F0} s", name, type, ShowWaitSeconds));
                failed++;
                DaggerfallUI.Instance.PopToHUD();
            }
            while (DoomerfallUi.MenuOpen)
                yield return null;
        }

        // A window that opens the next one as it closes, as the guild window opens a quest offer.
        IEnumerator Chain()
        {
            bool second = false;
            yield return Show("chained first", () =>
            {
                var box = new DaggerfallMessageBox(Ui, DaggerfallMessageBox.CommonMessageBoxButtons.Nothing, "The first of two windows.");
                box.OnClose += () => { second = true; Message("The second window, opened as the first closed.", false); };
                box.Show();
            }, true, true);
            // Closing the first opened the second in the same frame. It must be shown too.
            if (!second)
            {
                Log("FAIL chained second never opened");
                failed++;
                yield break;
            }
            yield return Show("chained second", () => { }, false);
        }
    }
}
