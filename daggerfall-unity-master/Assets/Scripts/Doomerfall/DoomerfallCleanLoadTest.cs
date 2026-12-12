// Doomerfall test only (-dfcleanloadtest <file> close|dead), read by tools/clean_load. Starts itself from the flag; no
// game class calls it.
//   close: half a second into play, marks the character ready to level up (Daggerfall's own flag, with its level formula
//          lined up so no second level follows), without opening anything. Doom's -dfuitest then opens the sheet through
//          its character command, so the level-up runs inside a Doom menu, and the driver presses that key (Doom's close key).
//   dead:  when Daggerfall's player first dies (Doom's -dfloadtest death made a save just before), raises a level-up as
//          Daggerfall's skill check does (ready flag and the posted sheet). Doom cannot show it while dead, so the sheet is
//          kept open with its points unspent; then Doom's death screen loads the save.
// Logs, each time it changes, the top window, the cached sheet's rollout and the player's level, stats and max health,
// and after each load the cached sheet's state and the result of its Exit check.

using System;
using System.IO;
using System.Reflection;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallCleanLoadTest : MonoBehaviour
    {
        const BindingFlags Field = BindingFlags.Instance | BindingFlags.NonPublic;

        string path, mode, last;
        DoomerfallPositionSync sync;
        float readyAt, loadedAt = -1;
        bool armed;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfcleanloadtest");
            if (at < 0 || at + 2 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallCleanLoadTest");
            DontDestroyOnLoad(host);
            DoomerfallCleanLoadTest test = host.AddComponent<DoomerfallCleanLoadTest>();
            test.path = args[at + 1];
            test.mode = args[at + 2];
            File.WriteAllText(test.path, "cleanload: started " + test.mode + "\n");
            SaveLoadManager.OnLoad += data => { test.Write("loaded"); test.loadedAt = Time.realtimeSinceStartup + 0.5f; };
        }

        void Write(string line)
        {
            File.AppendAllText(path, string.Format("{0:F2} {1}\n", Time.realtimeSinceStartup, line));
        }

        void LateUpdate()
        {
            try
            {
                Arm();
                if (loadedAt > 0 && Time.realtimeSinceStartup > loadedAt)
                {
                    loadedAt = -1;
                    AfterLoad();
                }
            }
            catch (Exception e) { Write("error " + e.GetType().Name + " " + e.Message); armed = true; }
            string line;
            try { line = Describe(); }
            catch (Exception e) { line = "error " + e.GetType().Name + " " + e.Message; }
            if (line == last)
                return;
            last = line;
            Write(line);
        }

        void Arm()
        {
            if (armed || !GameManager.HasInstance)
                return;
            if (!sync)
                sync = FindObjectOfType<DoomerfallPositionSync>();
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            if (!sync || !sync.InGame || GameManager.Instance.SaveLoadManager.LoadInProgress || player == null)
            {
                readyAt = 0;
                return;
            }
            if (mode == "dead")
            {
                if (player.CurrentHealth > 0)
                    return;
            }
            else
            {
                if (readyAt == 0)
                    readyAt = Time.realtimeSinceStartup + 0.5f; // before Doom's -dfuitest opens the sheet (3 s into play)
                if (Time.realtimeSinceStartup < readyAt)
                    return;
            }
            armed = true;
            // Line the level formula up with the current level, so the level-up below is the only one.
            player.SetCurrentLevelUpSkillSum();
            player.StartingLevelUpSkillSum = player.CurrentLevelUpSkillSum + 28 - 15 * player.Level;
            player.ReadyToLevelUp = true;
            if (mode == "dead")
                DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenCharacterSheetWindow); // as PlayerEntity.CheckForLevelUp
            Write("armed level-up at level " + player.Level + (mode == "dead" ? " while dead" : ""));
        }

        static DaggerfallCharacterSheetWindow CachedSheet()
        {
            return typeof(DaggerfallUI).GetField("dfCharacterSheetWindow", Field).GetValue(DaggerfallUI.Instance) as DaggerfallCharacterSheetWindow;
        }

        // The cached sheet after a load, and what its Exit check does: it must not hold the old game's rollout.
        void AfterLoad()
        {
            DaggerfallCharacterSheetWindow sheet = CachedSheet();
            PlayerEntity p = GameManager.Instance.PlayerEntity;
            string before = Stats(p.Stats);
            Write("after load: " + Sheet(sheet) + " ready " + p.ReadyToLevelUp + " pending " + DoomerfallSkillXp.AttributePointsPending());
            bool closes = sheet == null || sheet.DoomerfallTryClose();
            if (!closes && DaggerfallUI.UIManager.TopWindow is DaggerfallMessageBox)
                DaggerfallUI.UIManager.PopWindow(); // only its "distribute the points" message, never reached when clean
            Write(string.Format("after load exit check: closes {0}, stats {1} -> {2}, level {3}", closes, before, Stats(p.Stats), p.Level));
        }

        static string Sheet(DaggerfallCharacterSheetWindow sheet)
        {
            if (sheet == null)
                return "sheet none";
            Type t = typeof(DaggerfallCharacterSheetWindow);
            bool leveling = (bool)t.GetField("leveling", Field).GetValue(sheet);
            var rollout = (StatsRollout)t.GetField("statsRollout", Field).GetValue(sheet);
            string view = string.Format("sheet leveling {0} pool {1}", leveling, leveling && rollout != null ? rollout.BonusPool : -1);
            if (leveling && rollout != null && rollout.WorkingStats != null)
                view += " working " + Stats(rollout.WorkingStats);
            return view;
        }

        static string Describe()
        {
            if (!DaggerfallUI.Instance || !GameManager.HasInstance || GameManager.Instance.PlayerEntity == null)
                return "none";
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            PlayerEntity p = GameManager.Instance.PlayerEntity;
            return string.Format("top {0} {1} | level {2} stats {3} maxhp {4} hp {5}", top == null ? "none" : top.GetType().Name,
                Sheet(CachedSheet()), p.Level, Stats(p.Stats), p.MaxHealth, p.CurrentHealth);
        }

        static string Stats(DaggerfallStats stats)
        {
            var values = new string[DaggerfallStats.Count];
            for (int i = 0; i < DaggerfallStats.Count; i++)
                values[i] = stats.GetPermanentStatValue(i).ToString();
            return string.Join(",", values);
        }
    }
}
