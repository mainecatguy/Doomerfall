// Doomerfall test only (-dfmagickasavetest, with -dfsynctest): a crowd spell's fractional magicka must survive a save and
// load. Spends a fractional cost, saves, loads and compares the fraction and the usable pool (DoomerfallCrowdSpells.Pool);
// then removes the saved value from the save file (an old save) and checks that it loads with 0. Logs
// "magicka save test: PASS|FAIL ..." lines and "magicka save test: finished" through the bridge log.

using System;
using System.Collections;
using System.IO;
using System.Text.RegularExpressions;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Serialization;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallMagickaSaveTest : MonoBehaviour
    {
        const string SaveName = "MagickaSaveTest";
        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        int passed, failed;
        bool loaded;

        internal static void Attach(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfmagickasavetest") < 0)
                return;
            var test = owner.gameObject.AddComponent<DoomerfallMagickaSaveTest>();
            test.bridge = owner;
            test.sync = positionSync;
            test.StartCoroutine(test.Run());
        }

        static PlayerEntity Player { get { return GameManager.Instance.PlayerEntity; } }

        void Check(string what, bool ok, string detail)
        {
            if (ok) passed++; else failed++;
            bridge.LogLine(string.Format("magicka save test: {0} {1}: {2}", ok ? "PASS" : "FAIL", what, detail));
        }

        IEnumerator Run()
        {
            while (!sync.InGame)
                yield return null;
            yield return new WaitForSecondsRealtime(2f);
            PlayerEntity p = Player;
            SaveLoadManager saves = GameManager.Instance.SaveLoadManager;
            p.CurrentMagicka = 10;
            p.MagickaDebt = 0;
            DoomerfallCrowdSpells.Spend(p, 2.35);
            double fraction = p.MagickaDebt, pool = DoomerfallCrowdSpells.Pool(p);
            int whole = p.CurrentMagicka;
            Check("a cast leaves a fraction", Math.Abs(fraction - 0.35) < 1e-6 && whole == 8, string.Format("fraction {0:0.0000}, magicka {1}, pool {2:0.0000}", fraction, whole, pool));

            saves.Save(p.Name, SaveName);
            yield return new WaitForSecondsRealtime(1.5f);
            p.MagickaDebt = 0.9;    // the live value is wrong on purpose: the load must bring back the saved one
            yield return Load(p.Name);
            p = Player;
            Check("fraction after load", Math.Abs(p.MagickaDebt - fraction) < 1e-9, string.Format("{0:0.0000} saved, {1:0.0000} loaded", fraction, p.MagickaDebt));
            Check("pool after load", Math.Abs(DoomerfallCrowdSpells.Pool(p) - pool) < 1e-9, string.Format("{0:0.0000} before, {1:0.0000} after", pool, DoomerfallCrowdSpells.Pool(p)));

            // An old save has no magickaDebt: take it out of the file.
            saves.Save(p.Name, SaveName);
            yield return new WaitForSecondsRealtime(1.5f);
            saves.EnumerateSaves();
            string file = Path.Combine(saves.GetSaveFolder(saves.FindSaveFolderByNames(p.Name, SaveName)), "SaveData.txt");
            string json = File.ReadAllText(file);
            Check("save holds the fraction", Regex.IsMatch(json, @"""magickaDebt""\s*:\s*0\.3"), file);
            File.WriteAllText(file, Regex.Replace(json, @",\s*""magickaDebt""\s*:\s*[-+0-9.eE]+", ""));
            Check("old save has no fraction", !File.ReadAllText(file).Contains("magickaDebt"), file);
            p.MagickaDebt = 0.9;
            yield return Load(p.Name);
            Check("old save loads with 0", Player.MagickaDebt == 0, "fraction " + Player.MagickaDebt);
            bridge.LogLine(string.Format("magicka save test: finished, {0} passed, {1} failed", passed, failed));
        }

        IEnumerator Load(string character)
        {
            SaveLoadManager saves = GameManager.Instance.SaveLoadManager;
            loaded = false;
            SaveLoadManager.OnLoad += OnLoaded;
            saves.EnumerateSaves();
            saves.Load(character, SaveName);
            float deadline = Time.unscaledTime + 12f;
            while (!loaded && Time.unscaledTime < deadline)
                yield return null;
            SaveLoadManager.OnLoad -= OnLoaded;
            GameManager.Instance.PauseGame(false);
            yield return new WaitForSecondsRealtime(1f);
            Check("load finished", loaded, character);
        }

        void OnLoaded(SaveData_v1 data) { loaded = true; }
    }
}
