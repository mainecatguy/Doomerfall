// Test only (-dfloadprobe): once a second, logs whether Daggerfall carries on after a load: quest machine ticks
// since the load, the screen fade, the game state, the pause, and where the player is. It changes nothing.
// tools/interior_load/run_interior_load.py reads these lines.
// -dfslowboot <ms> also makes every frame that long until the flow startup has ended, so that a -loadgame save
// arrives while Daggerfall is still starting, as it did by chance on a busy machine.
// -dfloadprobequest (tools/load_freeze/make_saves.py) starts LPTEST01 in a session that has loaded nothing, so the
// saves it makes carry a running quest: a chain of 3-minute quest clocks (15 s real at Daggerfall's time scale of 12),
// each one's task starting the next. Every probe line then also shows how many of its clocks have run out, and a load
// logs the count it restored, so a test sees whether the loaded quest's timers keep running.
// -dfloadprobenogui: after each load, FadeBehaviour gets no more GUI calls (the component is disabled), as when the window
// gets no GUI events at all (quest-foes t5 on 11-28: the load's fade stayed on for 30+ s over ~140 frames), so the
// load's fade cannot advance on its own.

using System;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.Serialization;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallLoadProbeTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        int questTicks;
        float nextLog;
        int slowBootMs;
        bool startQuest, loaded, noGui;
        const string QuestName = "LPTEST01";
        const int Clocks = 60;

        internal static void Attach(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            if (Array.IndexOf(args, "-dfloadprobe") < 0)
                return;
            DoomerfallLoadProbeTest probe = owner.gameObject.AddComponent<DoomerfallLoadProbeTest>();
            probe.bridge = owner;
            int at = Array.IndexOf(args, "-dfslowboot");
            if (at >= 0 && at + 1 < args.Length)
                int.TryParse(args[at + 1], out probe.slowBootMs);
            probe.startQuest = Array.IndexOf(args, "-dfloadprobequest") >= 0;
            probe.noGui = Array.IndexOf(args, "-dfloadprobenogui") >= 0;
        }

        void OnEnable()
        {
            QuestMachine.OnTick += Ticked;
            SaveLoadManager.OnStartLoad += Loading;
            SaveLoadManager.OnLoad += Loaded;
        }

        void OnDisable()
        {
            QuestMachine.OnTick -= Ticked;
            SaveLoadManager.OnStartLoad -= Loading;
            SaveLoadManager.OnLoad -= Loaded;
        }

        void Ticked() { questTicks++; }

        // Daggerfall's screen fade only advances in FadeBehaviour.OnGUI, so the probe counts the GUI calls it shares.
        int guiCalls;
        void OnGUI() { guiCalls++; }

        void Loading(SaveData_v1 data) { questTicks = 0; loaded = true; }

        void Loaded(SaveData_v1 data)
        {
            bridge.LogLine("loadprobe: restored " + QuestTimers());
            if (noGui)
            {
                DaggerfallUI.Instance.FadeBehaviour.enabled = false;
                bridge.LogLine("loadprobe: FadeBehaviour gets no GUI calls from now on (-dfloadprobenogui)");
            }
        }

        // The test quest's clocks that have run out, and the seconds left on the running one; empty without the quest.
        static string QuestTimers()
        {
            foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests())
            {
                Quest quest = QuestMachine.Instance.GetQuest(uid);
                if (quest == null || quest.QuestName != QuestName)
                    continue;
                int fired = 0, left = -1;
                for (int i = 1; i <= Clocks; i++)
                {
                    Clock clock = quest.GetClock(new Symbol("_c" + i + "_"));
                    if (clock != null && clock.Finished)
                        fired++;
                    else if (clock != null && clock.Enabled && left < 0)
                        left = clock.RemainingTimeInSeconds;
                }
                return string.Format("timers_fired={0} timer_left={1}", fired, left);
            }
            return "timers_fired=none";
        }

        void StartQuest()
        {
            var lines = new System.Collections.Generic.List<string> { "Quest: " + QuestName, "DisplayName: Load probe timers", "QRC:", "", "QBN:" };
            for (int i = 1; i <= Clocks; i++)
                lines.Add("Clock _c" + i + "_ 00:03");
            lines.Add("");
            lines.Add("--	Quest start-up:");
            lines.Add("	start timer _c1_");
            for (int i = 1; i < Clocks; i++)
            {
                lines.Add("");
                lines.Add("_c" + i + "_ task:");
                lines.Add("	start timer _c" + (i + 1) + "_");
            }
            Quest quest = QuestMachine.Instance.ParseQuest(QuestName, lines.ToArray());
            QuestMachine.Instance.StartQuest(quest);
            bridge.LogLine("loadprobe: started " + QuestName + " uid " + quest.UID);
        }

        void Update()
        {
            if (slowBootMs > 0)
            {
                if (bridge.PositionSync != null && bridge.PositionSync.Phase == Dfb.DF_PHASE_BOOT)
                    System.Threading.Thread.Sleep(slowBootMs);
                else
                    slowBootMs = 0; // Once only.
            }
            if (Time.unscaledTime < nextLog || !GameManager.HasInstance || !DaggerfallUI.HasInstance)
                return;
            nextLog = Time.unscaledTime + 1f;
            GameManager game = GameManager.Instance;
            if (!game.IsReady || game.StateManager == null)
                return;
            if (startQuest && !loaded && !GameManager.IsGamePaused) // A -dfsynctest town session stays in state Start.
            {
                startQuest = false;
                StartQuest();
            }
            PlayerEnterExit enter = game.PlayerEnterExit;
            bridge.LogLine(string.Format("loadprobe: quest_ticks={0} fade={1} in_game={2} paused={3} inside={4} state={5}", questTicks,
                DaggerfallUI.Instance.FadeBehaviour.FadeInProgress, game.StateManager.GameInProgress, GameManager.IsGamePaused,
                enter.IsPlayerInsideDungeon ? "dungeon" : enter.IsPlayerInside ? "building" : "outdoor", game.StateManager.CurrentState) + " " + QuestTimers() + " gui=" + guiCalls);
            guiCalls = 0;
        }
    }
}
