// Doomerfall test only (mainquest 02, tools/mainquest/mainquest_run.py).
// -dfmainquesttest STAGES: once the HUD has been up for a few seconds, starts each named main quest script (comma
// list, or "all" for _BRISIEN and every S0000*) one at a time, the way the main quest backbone does (parse, then
// QuestMachine.StartQuest), lets the quest machine run for a few seconds, and logs what the stage put in the world:
// each Place's chosen site and its quest markers, each Person and where it stands, each Foe and Item, the tasks set,
// the quest log entries and any quest the stage started itself. With -dfmainquestenter, a stage with a dungeon Place
// then moves the player into that dungeon the way its own 'teleport pc' does (Doom follows through its quest move),
// and logs whether Doom arrived. Every quest the stage started is then tombstoned and the global variables are put
// back, so the stages do not feed each other. Lines go to the bridge log as "mainquesttest:", then
// "mainquesttest: done".

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallMainQuestTest : MonoBehaviour
    {
        const float ArmAfter = 4f;
        const float RunSeconds = 4f;      // the quest machine ticks a stage's start tasks
        const float MoveSeconds = 120f;   // a dungeon conversion plus Doom's map load

        DoomerfallBridge bridge;
        string[] stages = new string[0];
        bool enter;
        readonly Dictionary<string, string[]> sets = new Dictionary<string, string[]>();
        float hudSince = -1;
        bool started;

        internal static void Apply(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfmainquesttest");
            if (at < 0)
                return;
            var test = owner.gameObject.AddComponent<DoomerfallMainQuestTest>();
            test.bridge = owner;
            test.enter = Array.IndexOf(args, "-dfmainquestenter") >= 0;
            int set = Array.IndexOf(args, "-dfmainquestset");   // STAGE:_task_+_task_;STAGE:... tasks to set after the start
            if (set >= 0 && set + 1 < args.Length)
                foreach (string part in args[set + 1].Split(';'))
                    if (part.Contains(":"))
                        test.sets[part.Split(':')[0]] = part.Split(':')[1].Split('+');
            string list = at + 1 < args.Length ? args[at + 1] : "all";
            if (list.Equals("all", StringComparison.OrdinalIgnoreCase))
                test.stages = Directory.GetFiles(QuestMachine.QuestSourceFolder, "*.txt")
                    .Select(Path.GetFileNameWithoutExtension)
                    .Where(n => n.StartsWith("S0000", StringComparison.OrdinalIgnoreCase) || n.Equals("_BRISIEN", StringComparison.OrdinalIgnoreCase))
                    .OrderBy(n => n.StartsWith("_") ? 0 : 1).ThenBy(n => n, StringComparer.OrdinalIgnoreCase).ToArray();
            else
                test.stages = list.Split(',');
        }

        void Update()
        {
            if (started || !GameManager.HasInstance || !DaggerfallUI.Instance || QuestMachine.Instance == null)
                return;
            // With moves, Doom must have finished loading its side first (a move sent during the load waits forever).
            bool doomReady = !enter || (bridge.PositionSync.Engaged && !bridge.PositionSync.LoadRunning);
            if (!(DaggerfallUI.UIManager.TopWindow is UserInterfaceWindows.DaggerfallHUD) || !GameManager.Instance.PlayerGPS.CurrentLocation.Loaded || !doomReady)
            {
                hudSince = -1;
                return;
            }
            if (hudSince < 0)
                hudSince = Time.realtimeSinceStartup;
            if (Time.realtimeSinceStartup - hudSince < ArmAfter)
                return;
            started = true;
            StartCoroutine(RunAll());
        }

        void Log(string format, params object[] args)
        {
            bridge.LogLine("mainquesttest: " + string.Format(format, args));
        }

        IEnumerator RunAll()
        {
            if (stages.Length == 1 && stages[0] == "running")
            {
                // A New Game: report the main quest stages Daggerfall itself started, and start nothing.
                yield return new WaitForSecondsRealtime(RunSeconds);
                foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests())
                {
                    Quest q = QuestMachine.Instance.GetQuest(uid);
                    Log("{0} running: {1}", q.QuestName, q.DisplayName);
                    Report(q.QuestName, q);
                }
                Log("done");
                yield break;
            }
            Log("{0} stage(s), enter {1}", stages.Length, enter);
            // Every stage starts from the starting town first (a remote Place picks its site from the player's region),
            // then, with -dfmainquestenter, a second pass moves into each stage's dungeon.
            foreach (bool move in enter ? new[] { false, true } : new[] { false })
                foreach (string stage in stages)
                {
                    float t0 = Time.realtimeSinceStartup;
                    yield return Stage(stage, move);
                    Log("{0} end ({1:F1} s)", stage, Time.realtimeSinceStartup - t0);
                }
            Log("done");
        }

        IEnumerator Stage(string name, bool move)
        {
            var player = GameManager.Instance.PlayerEntity;
            var globals = player.GlobalVars.SerializeGlobalVars();
            var before = new HashSet<ulong>(QuestMachine.Instance.GetAllQuests());
            Quest quest = null;
            string why = null;
            try
            {
                quest = QuestMachine.Instance.ParseQuest(name, File.ReadAllLines(Path.Combine(QuestMachine.QuestSourceFolder, name + ".txt")));
                if (quest != null)
                    QuestMachine.Instance.StartQuest(quest);
            }
            catch (Exception ex)
            {
                why = ex.GetType().Name + ": " + ex.Message;
            }
            if (quest == null || why != null)
            {
                Log(move ? "{0} enter skipped, no start: {1}" : "{0} START FAIL {1}", name, why ?? "parse failed (see the quest log)");
                yield break;
            }
            if (!move)
                Log("{0} started: {1}", name, quest.DisplayName);
            yield return new WaitForSecondsRealtime(RunSeconds);
            if (!move)
            {
                try
                {
                    Report(name, quest);
                }
                catch (Exception ex)
                {
                    Log("{0} REPORT FAIL {1}: {2} | {3}", name, ex.GetType().Name, ex.Message, (ex.StackTrace ?? "").Split('\n')[0].Trim());
                }
            }
            foreach (ulong uid in QuestMachine.Instance.GetAllQuests().Where(u => !before.Contains(u) && u != quest.UID && !move))
                Log("{0} started quest {1}", name, QuestMachine.Instance.GetQuest(uid).QuestName);
            // The stage's own message boxes pause Doom while open; a player would read and close them.
            for (int i = 0; i < 8 && !(DaggerfallUI.UIManager.TopWindow is UserInterfaceWindows.DaggerfallHUD); i++)
            {
                if (!move)
                    Log("{0} closes window {1}", name, DaggerfallUI.UIManager.TopWindow.GetType().Name);
                DaggerfallUI.UIManager.PopWindow();
                yield return null;
            }

            if (!move && sets.ContainsKey(name))
                yield return SetTasks(name, quest, sets[name]);

            if (move && !quest.QuestTombstoned)
            {
                Place dungeon = quest.GetAllResources(typeof(Place)).Cast<Place>()
                    .FirstOrDefault(p => p.SiteDetails.siteType == SiteTypes.Dungeon && p.SiteDetails.questSpawnMarkers != null && p.SiteDetails.questSpawnMarkers.Length > 0);
                if (dungeon != null)
                    yield return Enter(name, quest, dungeon);
            }

            foreach (ulong uid in QuestMachine.Instance.GetAllQuests().Where(u => !before.Contains(u)))
            {
                Quest q = QuestMachine.Instance.GetQuest(uid);
                if (q != null && !q.QuestTombstoned)
                    QuestMachine.Instance.TombstoneQuest(q);
            }
            player.GlobalVars.DeserializeGlobalVars(globals);
        }

        void Report(string name, Quest quest)
        {
            if (quest.QuestTombstoned)
            {
                Log("{0} state: ended itself (tombstoned)", name);
                return;
            }
            Log("{0} state: complete {1}, tombstoned {2}, log entries {3}, tasks set: {4}", name, quest.QuestComplete, quest.QuestTombstoned,
                quest.GetLogMessages().Length, string.Join(" ", quest.GetTaskStates().Where(t => t.set).Select(t => t.symbol.Name).ToArray()));
            foreach (Place p in quest.GetAllResources(typeof(Place)).Cast<Place>())
            {
                SiteDetails s = p.SiteDetails;
                Log("{0} place {1}: {2} {3}/{4}{5}, map {6}, spawn markers {7}, item markers {8}", name, p.Symbol.Original, s.siteType, s.regionName, s.locationName,
                    string.IsNullOrEmpty(s.buildingName) ? "" : " '" + s.buildingName + "'", s.mapId,
                    s.questSpawnMarkers == null ? 0 : s.questSpawnMarkers.Length, s.questItemMarkers == null ? 0 : s.questItemMarkers.Length);
            }
            foreach (Person p in quest.GetAllResources(typeof(Person)).Cast<Person>())
            {
                Symbol at = p.GetAssignedPlaceSymbol();
                Place home = p.GetHomePlace();
                Log("{0} person {1}: {2}, questor {3}, placed at {4}, home {5}, hidden {6}", name, p.Symbol.Original, p.DisplayName, p.IsQuestor,
                    at == null ? "-" : at.Original, home == null ? "-" : home.Symbol.Original, p.IsHidden);
            }
            foreach (Foe f in quest.GetAllResources(typeof(Foe)).Cast<Foe>())
                Log("{0} foe {1}: {2} x{3}", name, f.Symbol.Original, f.FoeType, f.SpawnCount);
            foreach (Item i in quest.GetAllResources(typeof(Item)).Cast<Item>())
                Log("{0} item {1}: {2}", name, i.Symbol.Original, i.DaggerfallUnityItem != null ? i.DaggerfallUnityItem.LongName : "-");
        }

        // Sets the stage's tasks one by one, as its own conditions would, and logs every Daggerfall window that opens
        // (a video shows as DaggerfallVidPlayerWindow), then closes them as a player would.
        IEnumerator SetTasks(string name, Quest quest, string[] tasks)
        {
            foreach (string task in tasks)
            {
                quest.StartTask(new Symbol(task));
                Log("{0} set task {1}", name, task);
                var seen = new HashSet<string>();
                float until = Time.realtimeSinceStartup + RunSeconds;
                while (Time.realtimeSinceStartup < until)
                {
                    var top = DaggerfallUI.UIManager.TopWindow;
                    if (top != null && !(top is UserInterfaceWindows.DaggerfallHUD) && seen.Add(top.GetType().Name))
                        Log("{0} task {1} opened window {2}", name, task, top.GetType().Name);
                    yield return null;
                }
                for (int i = 0; i < 8 && !(DaggerfallUI.UIManager.TopWindow is UserInterfaceWindows.DaggerfallHUD); i++)
                {
                    DaggerfallUI.UIManager.PopWindow();
                    yield return null;
                }
                Log("{0} task {1} done, quest ended {2}", name, task, quest.QuestTombstoned);
            }
        }

        IEnumerator Enter(string name, Quest quest, Place dungeon)
        {
            var move = (TeleportPc)new TeleportPc(quest).CreateNew("teleport pc to " + dungeon.Symbol.Name, quest);
            float until = Time.realtimeSinceStartup + MoveSeconds;
            float t0 = Time.realtimeSinceStartup;
            Log("{0} enter {1} ({2})", name, dungeon.Symbol.Original, dungeon.SiteDetails.locationName);
            while (!move.IsComplete && Time.realtimeSinceStartup < until)
            {
                move.Update(null);
                yield return null;
            }
            yield return new WaitForSecondsRealtime(1f);   // the hold starts when Daggerfall finishes its side
            while (bridge.PositionSync.QuestMoveHold && Time.realtimeSinceStartup < until)
                yield return null;
            var gps = GameManager.Instance.PlayerGPS;
            Log("{0} enter result: daggerfall move complete {1}, hold released {2}, inside dungeon {3} at {4}, {5:F1} s", name, move.IsComplete,
                !bridge.PositionSync.QuestMoveHold, GameManager.Instance.PlayerEnterExit.IsPlayerInsideDungeon, gps.CurrentLocation.Name,
                Time.realtimeSinceStartup - t0);
            yield return new WaitForSecondsRealtime(2f);   // Doom settles before the next stage moves again
        }
    }
}
