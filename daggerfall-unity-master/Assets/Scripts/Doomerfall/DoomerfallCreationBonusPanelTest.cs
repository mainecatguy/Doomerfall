// Doomerfall test only (-dfcreationpaneltest <dir>): opens the New Game wizard's "Add bonus points" window for a Warrior,
// screenshots it, uses its spinner, Save Roll, Load Roll, Reroll and OK through their own handlers, and checks the
// wizard moves on to the skills window and back. Writes report.txt, then quits. -dfcreationpanelplain runs the same
// steps without hiding anything (plain Daggerfall Unity). Needs no bridge session: it sets
// DoomerfallCreationBonusPanel.HideWithoutSession. Starts itself from the flag; no game class calls it.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Player;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Game.Utility;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallCreationBonusPanelTest : MonoBehaviour
    {
        string dir;
        bool plain;
        readonly StringBuilder report = new StringBuilder();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfcreationpaneltest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallCreationBonusPanelTest");
            DontDestroyOnLoad(host);
            var test = host.AddComponent<DoomerfallCreationBonusPanelTest>();
            test.dir = args[at + 1];
            test.plain = Array.IndexOf(args, "-dfcreationpanelplain") >= 0;
        }

        IEnumerator Start()
        {
            // Same scene start as DoomerfallAttributeHelpTest.
            float giveUp = Time.realtimeSinceStartup + 60;
            while ((DaggerfallUnity.Instance == null || !DaggerfallUnity.Instance.IsReady) && Time.realtimeSinceStartup < giveUp)
                yield return null;
            Application.runInBackground = true;
            if (GameObject.FindWithTag("Player") == null)
                yield return SceneManager.LoadSceneAsync(1);
            while ((GameObject.FindWithTag("Player") == null || DaggerfallUI.Instance == null || !GameManager.Instance.IsReady)
                && Time.realtimeSinceStartup < giveUp)
                yield return null;
            StartGameBehaviour start = FindObjectOfType<StartGameBehaviour>();
            if (start != null)
                start.EnableVideos = false;
            if (DaggerfallUI.Instance != null)
                DaggerfallUI.Instance.enableVideos = false;
            for (int i = 0; i < 5; i++)
                yield return null;
            Directory.CreateDirectory(dir);
            if (GameObject.FindWithTag("Player") == null)
                report.AppendLine("error: the game scene never loaded (is the Arena2 path set?)");
            else
            {
                DaggerfallUI.Instance.PopToHUD();
                yield return new WaitForSecondsRealtime(2f);
                IEnumerator run = Run();
                while (true)
                {
                    bool more;
                    try { more = run.MoveNext(); }
                    catch (Exception e) { report.AppendLine("error " + e); more = false; }
                    if (!more) break;
                    yield return run.Current;
                }
            }
            File.WriteAllText(Path.Combine(dir, "report.txt"), report.ToString());
            Application.Quit();
        }

        static T Field<T>(object target, string name)
        {
            return (T)target.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic).GetValue(target);
        }

        static void Call(object target, string name, params object[] args)
        {
            target.GetType().GetMethod(name, BindingFlags.Instance | BindingFlags.NonPublic).Invoke(target, args);
        }

        static void Click(object window, string handler) { Call(window, handler, null, Vector2.zero); }

        void Check(string name, bool ok, string detail)
        {
            report.AppendLine((ok ? "PASS " : "FAIL ") + name + ": " + detail);
        }

        IEnumerator Frames(int count)
        {
            for (int i = 0; i < count; i++)
                yield return null;
        }

        IEnumerator Shot(string name)
        {
            yield return Frames(10);
            yield return new WaitForEndOfFrame();
            Texture2D shot = ScreenCapture.CaptureScreenshotAsTexture();
            File.WriteAllBytes(Path.Combine(dir, name + ".png"), shot.EncodeToPNG());
            Destroy(shot);
            yield return Frames(3);
        }

        void CheckLabels(string when, CreateCharAddBonusStats window)
        {
            var shown = new List<string>();
            foreach (string name in new[] { "damageModifierLabel", "maxEncumbranceLabel", "spellPointsLabel", "magicResistLabel",
                "toHitModifierLabel", "hitPointsModifierLabel", "healingRateModifierLabel" })
            {
                TextLabel label = Field<TextLabel>(window, name);
                if (label.Enabled)
                    shown.Add(label.Text);
            }
            Check(when + " bonus numbers", shown.Count == (plain ? 7 : 0), shown.Count + " shown [" + string.Join(",", shown.ToArray()) + "]");
        }

        // Eight boxes with the shared descriptions, each text fitting its 104 x 20 box; the roll buttons moved right.
        void CheckBoxes(string when, CreateCharAddBonusStats window)
        {
            var bad = new List<string>();
            for (int i = 0; i < DaggerfallStats.Count; i++)
            {
                TextLabel label = DoomerfallCreationBonusPanel.BoxLabels[i];
                string want = DoomerfallAttributeText.For((DaggerfallConnect.DFCareer.Stats)i);
                if (label == null || label.Text != want || want.Length == 0)
                    bad.Add("box " + i + " text");
                else
                {
                    report.AppendLine(string.Format("  box {0}: {1} lines, {2} x {3} of 96 x 16", i, label.NumTextLines, label.TextWidth, label.TextHeight));
                    if (label.TextHeight > 16 || label.TextWidth > 96)
                        report.AppendLine("  NOTE box " + i + " overflows its box (the text is not reworded)");
                }
            }
            Check(when + " eight attribute boxes", !plain ? bad.Count == 0 : DoomerfallCreationBonusPanel.BoxLabels[0] == null,
                bad.Count == 0 ? "ok" : string.Join(",", bad.ToArray()));
            var rects = new List<string>();
            foreach (BaseScreenComponent c in window.NativePanel.Components)
                if (c is Button && c.Size.x > 60 && c.Size.x < 80)
                    rects.Add(c.Position.ToString() + c.Size.ToString());
            report.AppendLine("  roll buttons: " + string.Join(" ", rects.ToArray()));
        }

        IEnumerator Run()
        {
            DoomerfallCreationBonusPanel.HideWithoutSession = !plain;
            report.AppendLine(plain ? "mode plain" : "mode hidden");
            IUserInterfaceManager ui = DaggerfallUI.Instance.UserInterfaceManager;
            var wizard = new StartNewGameWizard(ui);
            CharacterDocument doc = Field<CharacterDocument>(wizard, "characterDocument");
            doc.career = DaggerfallEntity.GetClassCareerTemplate(ClassCareers.Warrior);
            doc.raceTemplate = new Breton();
            doc.biographyEffects = new List<string>();
            Call(wizard, "SetAddBonusStatsWindow");
            yield return Frames(5);
            var window = ui.TopWindow as CreateCharAddBonusStats;
            Check("stats window opens", window != null, ui.TopWindow == null ? "none" : ui.TopWindow.GetType().Name);
            if (window == null)
                yield break;
            CheckLabels("first roll", window);
            if (!plain)
                CheckBoxes("first roll", window);
            yield return Shot("1_first_roll");

            StatsRollout rollout = Field<StatsRollout>(window, "statsRollout");
            int pool = rollout.BonusPool, strength = rollout.WorkingStats.PermanentStrength;
            Call(rollout, "Spinner_OnUpButtonClicked");
            Check("spinner adds a point", rollout.BonusPool == pool - 1 && rollout.WorkingStats.PermanentStrength == strength + 1,
                string.Format("pool {0}->{1}, strength {2}->{3}", pool, rollout.BonusPool, strength, rollout.WorkingStats.PermanentStrength));
            Click(window, "SaveRoll_OnMouseClick");
            Click(window, "RerollButton_OnMouseClick");
            CheckLabels("reroll", window);
            Click(window, "LoadRoll_OnMouseClick");
            Check("load roll restores the saved roll", rollout.BonusPool == pool - 1 && rollout.WorkingStats.PermanentStrength == strength + 1,
                string.Format("pool {0}, strength {1}", rollout.BonusPool, rollout.WorkingStats.PermanentStrength));

            Click(window, "OkButton_OnMouseClick");
            yield return Frames(5);
            var box = ui.TopWindow as DaggerfallMessageBox;
            Check("OK with points left warns", box != null, ui.TopWindow.GetType().Name);
            if (box != null)
                box.CloseWindow();
            yield return Frames(5);

            // Spend the pool, moving to the next attribute when one is at its maximum.
            for (int stat = 0; stat < DaggerfallStats.Count && rollout.BonusPool > 0; stat++)
            {
                Call(rollout, "SelectStat", stat);
                for (int i = 0; i < 20; i++)
                    Call(rollout, "Spinner_OnUpButtonClicked");
            }
            CheckLabels("points spent", window);
            yield return Shot("2_points_spent");
            int[] chosen = new int[DaggerfallStats.Count];
            for (int i = 0; i < chosen.Length; i++)
                chosen[i] = rollout.WorkingStats.GetPermanentStatValue(i);

            Click(window, "OkButton_OnMouseClick");
            yield return Frames(5);
            var skills = ui.TopWindow as CreateCharAddBonusSkills;
            Check("OK moves on to skills", skills != null, ui.TopWindow.GetType().Name);
            bool kept = true;
            for (int i = 0; i < chosen.Length; i++)
                kept &= doc.workingStats.GetPermanentStatValue(i) == chosen[i];
            Check("character keeps the chosen attributes", kept, string.Join(",", Array.ConvertAll(chosen, v => v.ToString())));
            if (skills == null)
                yield break;
            yield return Shot("3_skills");

            skills.CancelWindow(); // back to the attribute screen
            yield return Frames(5);
            Check("back returns to the stats window", ui.TopWindow == window, ui.TopWindow.GetType().Name);
            CheckLabels("returned", window);
            yield return Shot("4_returned");
            report.AppendLine("done");
        }
    }
}
