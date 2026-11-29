// Doomerfall test only, run by tools/drlafatigue/drlafatigue.py: -dffisttest <log>.
// The Doom harness punches, uppercuts and kicks. This fills fatigue first, logs it after those moves, saves, logs it after
// more kicks, loads and logs what came back, then leaves little fatigue so the next kicks exhaust the character, and logs
// what Daggerfall does.

using System;
using System.Collections;
using System.IO;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallFistFatigueTest : MonoBehaviour
    {
        const string SaveName = "FistFatigueTest";
        string path;
        DoomerfallPositionSync sync;

        // DoomerfallBridge.Init. Does nothing without the flag.
        internal static void Attach(GameObject host, DoomerfallPositionSync positionSync, string[] args)
        {
            int i = Array.IndexOf(args, "-dffisttest");
            if (i < 0 || i + 1 >= args.Length)
                return;
            var t = host.AddComponent<DoomerfallFistFatigueTest>();
            t.path = args[i + 1];
            t.sync = positionSync;
        }

        static PlayerEntity P { get { return GameManager.Instance.PlayerEntity; } }

        void Log(string what)
        {
            File.AppendAllText(path, string.Format("{0:F1} {1} fatigue {2}/{3} (sheet {4}) health {5} stamina {6} time {7}\n",
                Time.realtimeSinceStartup, what, P.CurrentFatigue, P.MaxFatigue, P.CurrentFatigue / DaggerfallEntity.FatigueMultiplier,
                P.CurrentHealth, DoomerfallFistFatigue.Total, DaggerfallUnity.Instance.WorldTime.Now.ToClassicDaggerfallTime()));
        }

        IEnumerator UntilCharged(uint total, float seconds)
        {
            float until = Time.realtimeSinceStartup + seconds;
            while (DoomerfallFistFatigue.Total < total && Time.realtimeSinceStartup < until)
                yield return null;
            yield return new WaitForSecondsRealtime(2f);
        }

        IEnumerator Start()
        {
            while (!sync.InGame || sync.Phase != Dfb.DF_PHASE_PLAY || !GameManager.HasInstance || P == null)
                yield return null;
            P.CurrentFatigue = P.MaxFatigue;
            Log("FFSTART");

            yield return UntilCharged(360, 150f);
            Log("FFMOVES");
            SaveLoadManager saves = GameManager.Instance.SaveLoadManager;
            string character = P.Name;
            saves.Save(character, SaveName);
            Log("FFSAVE");

            yield return UntilCharged(460, 60f);
            Log("FFSPENT");
            saves.Load(character, SaveName);
            yield return null;
            while (saves.LoadInProgress)
                yield return null;
            Log("FFLOADED");

            yield return new WaitForSecondsRealtime(4f);
            P.CurrentFatigue = 60;
            Log("FFLOW");
            float until = Time.realtimeSinceStartup + 60f;
            while (!(DaggerfallUI.UIManager.TopWindow is DaggerfallMessageBox) && P.CurrentHealth > 0 && Time.realtimeSinceStartup < until)
                yield return null;
            Log(string.Format("FFEXHAUSTED window {0} paused {1}", DaggerfallUI.UIManager.TopWindow.GetType().Name, GameManager.IsGamePaused));
            yield return new WaitForSecondsRealtime(5f);
            Log("FFHELD");
            var box = DaggerfallUI.UIManager.TopWindow as DaggerfallMessageBox;
            if (box != null)
                box.CloseWindow();
            yield return new WaitForSecondsRealtime(5f);
            Log(string.Format("FFAFTER window {0} paused {1}", DaggerfallUI.UIManager.TopWindow.GetType().Name, GameManager.IsGamePaused));
            Log("FFDONE");
        }
    }
}
