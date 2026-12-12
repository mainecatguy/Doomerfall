// Doomerfall test only (-dfsummarysheettest <dir>): opens the New Game wizard's summary sheet for a Warrior and
// screenshots it, as a Doomerfall flow session sees it (reflex list painted out; the flow session is faked by setting
// DoomerfallNewGame's instance) and, with -dfsummarysheetplain, as plain Daggerfall Unity shows it. Writes report.txt,
// then quits. Starts itself from the flag; no game class calls it.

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
    internal sealed class DoomerfallSummarySheetTest : MonoBehaviour
    {
        string dir;
        bool plain;
        readonly StringBuilder report = new StringBuilder();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfsummarysheettest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallSummarySheetTest");
            DontDestroyOnLoad(host);
            var test = host.AddComponent<DoomerfallSummarySheetTest>();
            test.dir = args[at + 1];
            test.plain = Array.IndexOf(args, "-dfsummarysheetplain") >= 0;
        }

        IEnumerator Start()
        {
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
            DaggerfallUI.Instance.enableVideos = false;
            for (int i = 0; i < 5; i++)
                yield return null;
            Directory.CreateDirectory(dir);
            DaggerfallUI.Instance.PopToHUD();
            yield return new WaitForSecondsRealtime(2f);

            FieldInfo inst = typeof(DoomerfallNewGame).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
            if (!plain)
                inst.SetValue(null, host2());
            report.AppendLine(plain ? "mode plain" : "mode doomerfall; FixedReflexes " + DoomerfallNewGame.FixedReflexes);
            IUserInterfaceManager ui = DaggerfallUI.Instance.UserInterfaceManager;
            var wizard = new StartNewGameWizard(ui);
            var doc = (CharacterDocument)typeof(StartNewGameWizard).GetField("characterDocument", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(wizard);
            doc.career = DaggerfallEntity.GetClassCareerTemplate(ClassCareers.Warrior);
            doc.raceTemplate = new Breton();
            doc.biographyEffects = new List<string>();
            doc.name = "Test";
            typeof(StartNewGameWizard).GetMethod("SetSummaryWindow", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(wizard, null);
            for (int i = 0; i < 15; i++)
                yield return null;
            report.AppendLine("top: " + ui.TopWindow.GetType().Name);
            yield return new WaitForEndOfFrame();
            Texture2D shot = ScreenCapture.CaptureScreenshotAsTexture();
            File.WriteAllBytes(Path.Combine(dir, "summary.png"), shot.EncodeToPNG());
            Destroy(shot);
            report.AppendLine("done");
            File.WriteAllText(Path.Combine(dir, "report.txt"), report.ToString());
            Application.Quit();
        }

        DoomerfallNewGame host2()
        {
            return gameObject.AddComponent<DoomerfallNewGame>(); // never Init'ed, so it does nothing
        }
    }
}
