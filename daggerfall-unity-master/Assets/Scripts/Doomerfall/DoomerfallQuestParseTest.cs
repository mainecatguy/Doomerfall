// Doomerfall test only.
// -dfquestparsetest [PASSES]: once the player has stood in a building or dungeon with the HUD up for a few seconds,
// parses every shipped quest script in StreamingAssets/Quests with Daggerfall Unity's own quest parser, from where the
// player stands (Place lines pick their sites from this town and region), PASSES times (default 2, since remote sites
// are picked at random). Then it takes C0B00Y03 (The Missing Scholar) through the guild offer path
// (QuestListsManager.SelectQuest, which a Temple's "Get quest" uses). Nothing is started. Each failure is logged with
// its exception type, message and innermost frames to the bridge log as "questparsetest:" lines, then "questparsetest: done".

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestParseTest : MonoBehaviour
    {
        const float ArmAfter = 4f;

        DoomerfallBridge bridge;
        int passes = 2;
        float hudSince = -1;
        bool done;

        internal void Init(DoomerfallBridge owner)
        {
            bridge = owner;
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfquestparsetest");
            int n;
            if (at >= 0 && at + 1 < args.Length && int.TryParse(args[at + 1], out n) && n > 0)
                passes = n;
        }

        void Update()
        {
            if (done || !GameManager.HasInstance || !DaggerfallUI.Instance || QuestMachine.Instance == null)
                return;
            if (!(DaggerfallUI.UIManager.TopWindow is UserInterfaceWindows.DaggerfallHUD) || GameManager.Instance.PlayerGPS.CurrentLocation.Loaded == false)
            {
                hudSince = -1;
                return;
            }
            if (hudSince < 0)
                hudSince = Time.realtimeSinceStartup;
            if (Time.realtimeSinceStartup - hudSince < ArmAfter)
                return;
            done = true;
            Run();
        }

        void Run()
        {
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            bridge.LogLine(string.Format("questparsetest: from {0}/{1}, inside building {2}, inside dungeon {3}, {4} pass(es)",
                gps.CurrentRegionName, gps.CurrentLocation.Name, GameManager.Instance.PlayerEnterExit.IsPlayerInsideBuilding,
                GameManager.Instance.PlayerEnterExit.IsPlayerInsideDungeon, passes));
            string[] files = Directory.GetFiles(QuestMachine.QuestSourceFolder, "*.txt")
                .Where(f => !Path.GetFileName(f).StartsWith(QuestListsManager.QuestListPrefix, StringComparison.OrdinalIgnoreCase))
                .OrderBy(f => f, StringComparer.OrdinalIgnoreCase).ToArray();
            var failed = new SortedDictionary<string, string>();
            for (int pass = 1; pass <= passes; pass++)
            {
                foreach (string file in files)
                {
                    string name = Path.GetFileNameWithoutExtension(file);
                    try
                    {
                        new Parser().Parse(File.ReadAllLines(file), 0);
                    }
                    catch (Exception ex)
                    {
                        Exception inner = ex;
                        while (inner.InnerException != null)
                            inner = inner.InnerException;
                        string frames = string.Join(" < ", (inner.StackTrace ?? "").Split('\n').Take(3).Select(s => s.Trim()).ToArray());
                        string why = string.Format("{0}: {1} | {2}", inner.GetType().Name, inner.Message, frames);
                        if (!failed.ContainsKey(name))
                            failed[name] = why;
                        bridge.LogLine(string.Format("questparsetest: pass {0} FAIL {1}: {2}", pass, name, why));
                    }
                }
            }
            bridge.LogLine(string.Format("questparsetest: {0} quest scripts, {1} failed at least once: {2}", files.Length, failed.Count, string.Join(" ", failed.Keys.ToArray())));

            // The offer path a Temple uses for C0B00Y03 (QuestList-Classic: HolyOrder, Member).
            var data = new QuestData { name = "C0B00Y03", path = QuestMachine.QuestSourceFolder, group = "HolyOrder", membership = 'M' };
            Quest offered = GameManager.Instance.QuestListsManager.SelectQuest(new List<QuestData> { data }, 0);
            bridge.LogLine("questparsetest: C0B00Y03 offer " + (offered != null ? "OK: " + offered.DisplayName : "FAILED (see quest log)"));
            bridge.LogLine("questparsetest: done");
        }
    }
}
