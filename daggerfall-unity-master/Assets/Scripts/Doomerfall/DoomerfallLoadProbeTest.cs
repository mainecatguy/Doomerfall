// Test only (-dfloadprobe): once a second, logs whether Daggerfall carries on after a load: quest machine ticks
// since the load, the screen fade, the game state, the pause, and where the player is. It changes nothing.
// tools/interior_load/run_interior_load.py reads these lines.
// -dfslowboot <ms> also makes every frame that long until the flow startup has ended, so that a -loadgame save
// arrives while Daggerfall is still starting, as it did by chance on a busy machine.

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
        }

        void OnEnable()
        {
            QuestMachine.OnTick += Ticked;
            SaveLoadManager.OnStartLoad += Loading;
        }

        void OnDisable()
        {
            QuestMachine.OnTick -= Ticked;
            SaveLoadManager.OnStartLoad -= Loading;
        }

        void Ticked() { questTicks++; }

        void Loading(SaveData_v1 data) { questTicks = 0; }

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
            PlayerEnterExit enter = game.PlayerEnterExit;
            bridge.LogLine(string.Format("loadprobe: quest_ticks={0} fade={1} in_game={2} paused={3} inside={4} state={5}", questTicks,
                DaggerfallUI.Instance.FadeBehaviour.FadeInProgress, game.StateManager.GameInProgress, GameManager.IsGamePaused,
                enter.IsPlayerInsideDungeon ? "dungeon" : enter.IsPlayerInside ? "building" : "outdoor", game.StateManager.CurrentState));
        }
    }
}
