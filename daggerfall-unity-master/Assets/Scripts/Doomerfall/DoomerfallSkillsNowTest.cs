// Doomerfall test only, run by tools/skillsnow/skillsnow.py: -dfskillsnowtest <log>.
// In a -dfflow session loaded from a save, once Daggerfall is in play at the HUD:
//  1. Primes every Skill XP skill (the gun skills) to one use short of its next point, and the level sums so two levels
//     are already earned (as if earlier skill points had earned them), and logs both.
//  2. Logs every change of a skill's value or uses while Doom's harness (tools/skillsnow/harness.zs) kills monsters with
//     the held gun, with the time, the level and whether a level-up is waiting. Skills should rise at once, uses carry
//     over, and the level must not rise.
//  3. Runs the skill and level check a rest's end runs (PlayerEntity.RaiseSkills, from RestFinishedPopup_OnClose), lets
//     the character sheet run every level-up (spending each bonus pool as a player would) and logs the levels.
//  4. Logs the gun skills (values and uses), waits for Doom's console to save and load the game, and logs them again.
// Starts only from the flag; DoomerfallBridge.Init holds the one-line hook.

using System;
using System.Collections;
using System.IO;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallSkillsNowTest : MonoBehaviour
    {
        const float WatchSeconds = 30f;

        string path;
        DoomerfallPositionSync sync;
        int loads;

        internal static void Attach(GameObject host, DoomerfallPositionSync positionSync, string[] args)
        {
            int i = Array.IndexOf(args, "-dfskillsnowtest");
            if (i < 0 || i + 1 >= args.Length)
                return;
            var t = host.AddComponent<DoomerfallSkillsNowTest>();
            t.path = args[i + 1];
            t.sync = positionSync;
            SaveLoadManager.OnLoad += t.OnLoad;
        }

        void OnDestroy() { SaveLoadManager.OnLoad -= OnLoad; }
        void OnLoad(SaveData_v1 data) { loads++; }

        void Log(string s) { File.AppendAllText(path, string.Format("{0:F2} {1}\n", Time.realtimeSinceStartup, s)); }

        static PlayerEntity P { get { return GameManager.Instance.PlayerEntity; } }
        static IUserInterfaceWindow Top { get { return DaggerfallUI.UIManager.TopWindow; } }
        static int Calc { get { return FormulaHelper.CalculatePlayerLevel(P.StartingLevelUpSkillSum, P.CurrentLevelUpSkillSum); } }

        bool AtHud()
        {
            return sync.InGame && sync.Phase == Dfb.DF_PHASE_PLAY && !sync.LoadRunning && GameManager.HasInstance && P != null &&
                DaggerfallUI.Instance && Top is DaggerfallHUD && !DoomerfallNewGame.HoldingCharacter;
        }

        string Guns()
        {
            string s = "";
            for (DFCareer.Skills k = 0; k < DFCareer.Skills.Count; k++)
                if (DoomerfallSkillXp.Buyable(k))
                    s += string.Format("{0} {1}/{2} (next {3}); ", k, P.Skills.GetPermanentSkillValue(k), P.SkillUses[(int)k],
                        DoomerfallSkillsNow.UsesForNextPoint(P, (int)k));
            return s;
        }

        IEnumerator Start()
        {
            Log("SNATTACHED");
            while (!AtHud())
                yield return null;
            int loadsAtStart = loads;
            yield return new WaitForSecondsRealtime(3f);
            while (!AtHud())
                yield return null;

            // 1. Prime.
            for (DFCareer.Skills k = 0; k < DFCareer.Skills.Count; k++)
                if (DoomerfallSkillXp.Buyable(k))
                    P.SkillUses[(int)k] = (short)Math.Max(0, DoomerfallSkillsNow.UsesForNextPoint(P, (int)k) - 1);
            P.SetCurrentLevelUpSkillSum();
            P.StartingLevelUpSkillSum = P.CurrentLevelUpSkillSum + 28 - 15 * (P.Level + 2);
            Log(string.Format("SNPRIMED {0} level {1}, earned level {2}, ready {3} | {4}", P.Name, P.Level, Calc, P.ReadyToLevelUp, Guns()));

            // 2. Watch.
            short[] values = new short[P.SkillUses.Length], uses = new short[P.SkillUses.Length];
            for (int i = 0; i < uses.Length; i++) { values[i] = P.Skills.GetPermanentSkillValue(i); uses[i] = P.SkillUses[i]; }
            int startLevel = P.Level;
            float until = Time.realtimeSinceStartup + WatchSeconds;
            while (Time.realtimeSinceStartup < until)
            {
                for (int i = 0; i < uses.Length; i++)
                {
                    short v = P.Skills.GetPermanentSkillValue(i), u = P.SkillUses[i];
                    if (v == values[i] && u == uses[i])
                        continue;
                    Log(string.Format("SNCHANGE {0} skill {1} -> {2}, uses {3} -> {4} (next point needs {5}) | level {6}, earned {7}, ready {8}, top {9}",
                        (DFCareer.Skills)i, values[i], v, uses[i], u, DoomerfallSkillsNow.UsesForNextPoint(P, i), P.Level, Calc, P.ReadyToLevelUp, Top.GetType().Name));
                    values[i] = v; uses[i] = u;
                }
                yield return null;
            }
            Log(string.Format("SNWATCHED level {0} (was {1}), earned {2}, ready {3}", P.Level, startLevel, Calc, P.ReadyToLevelUp));

            // 3. The rest's skill and level check, then the character sheet's level-ups.
            P.RaiseSkills();
            Log(string.Format("SNREST check ran: level {0}, earned {1}, ready {2}", P.Level, Calc, P.ReadyToLevelUp));
            until = Time.realtimeSinceStartup + 5;
            while (!(Top is DaggerfallCharacterSheetWindow) && Time.realtimeSinceStartup < until)
                yield return null;
            var sheet = Top as DaggerfallCharacterSheetWindow;
            Log(string.Format("SNSHEET open {0}, level {1}", sheet != null, P.Level));
            FieldInfo rolloutField = typeof(DaggerfallCharacterSheetWindow).GetField("statsRollout", BindingFlags.NonPublic | BindingFlags.Instance);
            for (int n = 0; sheet != null && n < 6; n++)
            {
                yield return new WaitForSecondsRealtime(0.5f);
                var rollout = (StatsRollout)rolloutField.GetValue(sheet);
                int pool = rollout.BonusPool;
                rollout.BonusPool = 0; // as if the player spent them
                bool closes = sheet.DoomerfallTryClose();
                Log(string.Format("SNSPEND pool {0} spent, closes {1}, level now {2}, max hp {3}", pool, closes, P.Level, P.MaxHealth));
                if (closes)
                {
                    sheet.CloseWindow();
                    break;
                }
            }
            yield return new WaitForSecondsRealtime(1f);
            Log(string.Format("SNLEVELS level {0} (was {1}), earned {2}, ready {3}, top {4}", P.Level, startLevel, Calc, P.ReadyToLevelUp, Top.GetType().Name));

            // 4. Save and load (Doom's console).
            Log("SNBEFORESAVE " + Guns());
            until = Time.realtimeSinceStartup + 90;
            while (loads == loadsAtStart && Time.realtimeSinceStartup < until)
                yield return null;
            Log("SNLOADSEEN " + (loads != loadsAtStart));
            until = Time.realtimeSinceStartup + 20;
            while (!AtHud() && Time.realtimeSinceStartup < until)
                yield return null;
            yield return new WaitForSecondsRealtime(1f);
            Log(string.Format("SNAFTERLOAD level {0} | {1}", P.Level, Guns()));
            Log("SNDONE");
        }
    }
}
