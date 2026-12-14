// Doomerfall test only (mainquest 02, tools/mainquest/mainquest_run.py).
// -dfmainquesttest STAGES: once the HUD has been up for a few seconds, starts each named main quest script (comma
// list, or "all" for _BRISIEN and every S0000*) one at a time, the way the main quest backbone does (parse, then
// QuestMachine.StartQuest), lets the quest machine run for a few seconds, and logs what the stage put in the world:
// each Place's chosen site and its quest markers, each Person and where it stands, each Foe and Item, the tasks set,
// the quest log entries and any quest the stage started itself. With -dfmainquestenter, a stage with a dungeon Place
// then moves the player into that dungeon the way its own 'teleport pc' does (Doom follows through its quest move),
// and logs whether Doom arrived. Every quest the stage started is then tombstoned and the global variables are put
// back, so the stages do not feed each other. -dfmainquestset STAGE:_task_+_task_;... sets those tasks of a stage one by
// one after its start (the runner's --steps lists the tasks world events set) and logs what each step did. Lines go to the bridge log as "mainquesttest:", then
// "mainquesttest: done".
// -dfmainquestkeep (with -dfmainquestenter, for the QA bot, tools/qa/qa.py): one pass only; each stage starts, sets its
// -dfmainquestset tasks, moves into its dungeon and is left running (not tombstoned), so the bot can play it there.
// Its quest state is logged again every few seconds while it changes ("mainquesttest: <stage> kept ...").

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
        bool enter, keep;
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
            test.keep = test.enter && Array.IndexOf(args, "-dfmainquestkeep") >= 0;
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
            // A New Game opens with _BRISIEN's "You wake..." box; once the game is running, the player reads and closes it.
            if (stages.Length == 1 && stages[0] == "running" && DaggerfallUI.UIManager.TopWindow is UserInterfaceWindows.DaggerfallMessageBox
                && GameManager.Instance.PlayerEnterExit.IsPlayerInsideDungeon && QuestMachine.Instance.GetAllActiveQuests().Length > 0)
            {
                Log("closes window DaggerfallMessageBox");
                DaggerfallUI.UIManager.PopWindow();
                return;
            }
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
                // Then play on in the stages that game is running, in the -dfmainquestset order, including stages the
                // steps start (the backbone's level gate starts S0000001).
                foreach (string stage in sets.Keys.ToArray())
                {
                    Quest q = QuestMachine.Instance.GetAllActiveQuests().Select(u => QuestMachine.Instance.GetQuest(u))
                        .FirstOrDefault(x => x != null && x.QuestName.Equals(stage, StringComparison.OrdinalIgnoreCase) && !x.QuestTombstoned);
                    if (q == null)
                    {
                        Log("{0} NOT RUNNING: Daggerfall has not started it", stage);
                        continue;
                    }
                    Log("{0} playing on: {1}", stage, q.DisplayName);
                    yield return SetTasks(stage, q, sets[stage]);
                    Report(stage, q);
                }
                Log("done");
                yield break;
            }
            Log("{0} stage(s), enter {1}", stages.Length, enter);
            // Every stage starts from the starting town first (a remote Place picks its site from the player's region),
            // then, with -dfmainquestenter, a second pass moves into each stage's dungeon.
            foreach (bool move in keep ? new[] { false } : enter ? new[] { false, true } : new[] { false })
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
            for (int i = 0; i < 8 && !(DaggerfallUI.UIManager.TopWindow is UserInterfaceWindows.DaggerfallHUD) && !(DaggerfallUI.UIManager.TopWindow is UserInterfaceWindows.DaggerfallVidPlayerWindow); i++)
            {
                if (!move)
                    Log("{0} closes window {1}", name, DaggerfallUI.UIManager.TopWindow.GetType().Name);
                DaggerfallUI.UIManager.PopWindow();
                yield return null;
            }

            if (!move && sets.ContainsKey(name))
                yield return SetTasks(name, quest, sets[name]);

            if ((move || keep) && !quest.QuestTombstoned)
            {
                Place dungeon = quest.GetAllResources(typeof(Place)).Cast<Place>()
                    .FirstOrDefault(p => p.SiteDetails.siteType == SiteTypes.Dungeon && p.SiteDetails.questSpawnMarkers != null && p.SiteDetails.questSpawnMarkers.Length > 0);
                if (dungeon != null)
                    yield return Enter(name, quest, dungeon);
            }
            if (keep)
            {
                Report(name, quest);
                StartCoroutine(Kept(name, quest));
                yield break;
            }

            foreach (ulong uid in QuestMachine.Instance.GetAllQuests().Where(u => !before.Contains(u)))
            {
                Quest q = QuestMachine.Instance.GetQuest(uid);
                if (q != null && !q.QuestTombstoned)
                    QuestMachine.Instance.TombstoneQuest(q);
            }
            player.GlobalVars.DeserializeGlobalVars(globals);
        }

        // -dfmainquestkeep: logs what changes in the kept stage (tasks set, items carried, people hidden, log entries,
        // the quest ending) while the bot plays it.
        IEnumerator Kept(string name, Quest quest)
        {
            State last = Snapshot(quest);
            Log("{0} kept running in {1}", name, GameManager.Instance.PlayerGPS.CurrentLocation.Name);
            // Each foe's pack leader ids, as Doom's monster ids (the bot's `reach <id>`; DoomerfallMonsters.FindFoe).
            foreach (Foe f in quest.GetAllResources(typeof(Foe)).Cast<Foe>())
                for (int m = 0; m < Math.Max(1, f.SpawnCount); m++)
                    Log("{0} kept foe {1} member {2}: leader id {3:x16}", name, f.Symbol.Original, m,
                        DoomerfallMonsters.MakeId(DoomerfallMonsters.FoeMemberHash(DoomerfallMonsters.FoeHash(quest.UID, f.Symbol.Name), m), 0));
            while (!quest.QuestTombstoned)
            {
                yield return new WaitForSecondsRealtime(2f);
                string diff = Diff(quest, last);
                if (!diff.StartsWith("tasks +[] -[], carried +[] -[], hidden +[] -[], log entries " + last.log + "->" + last.log + ","))
                    Log("{0} kept: {1}", name, diff);
                last = Snapshot(quest);
            }
            Log("{0} kept: quest ended", name);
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

        // Sets the stage's tasks one by one, as their own world conditions would (the player clicking, delivering,
        // killing, arriving), and logs what each did: windows opened (a video shows as DaggerfallVidPlayerWindow and is
        // left to play out; message boxes are closed as a player would), a quest move Doom had to follow, tasks the
        // step set in turn, quest items now carried, people hidden or shown, and any error Daggerfall logged.
        IEnumerator SetTasks(string name, Quest quest, string[] tasks)
        {
            var errors = new List<string>();
            Application.LogCallback onLog = (text, stack, type) =>
            {
                if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
                    errors.Add(text.Replace('\n', ' '));
            };
            Application.logMessageReceived += onLog;
            try
            {
                foreach (string task in tasks)
                {
                    if (quest.QuestTombstoned)
                    {
                        Log("{0} step {1} not reached: quest ended", name, task);
                        continue;
                    }
                    if (task.StartsWith("@"))   // @_place_: the player goes into that dungeon Place (a quest move)
                    {
                        Place to = quest.GetPlace(new Symbol(task.Substring(1)));
                        if (to == null || to.SiteDetails.questSpawnMarkers == null || to.SiteDetails.questSpawnMarkers.Length == 0)
                            Log("{0} step {1} MOVE FAIL: no such dungeon place with markers", name, task);
                        else
                            yield return Enter(name, quest, to);
                        continue;
                    }
                    // !Named_Person: the player clicks that named person (as Doom's Use does), for "when X is available".
                    bool click = task.StartsWith("!");
                    Task t = click ? null : quest.GetTask(new Symbol(task));
                    if (!click && t == null)
                    {
                        Log("{0} step {1} SET FAIL: no such task", name, task);
                        continue;
                    }
                    if (!click && t.IsTriggered)
                    {
                        Log("{0} step {1} already set by an earlier step", name, task);
                        continue;
                    }
                    var was = Snapshot(quest);
                    var quests = new HashSet<ulong>(QuestMachine.Instance.GetAllQuests());
                    errors.Clear();
                    GameObject clicker = null;
                    if (click)
                    {
                        clicker = new GameObject("mainquesttest click");
                        var npc = clicker.AddComponent<StaticNPC>();
                        npc.SetLayoutData(0, Entity.Genders.Male, Person.GetIndividualFactionID(task.Substring(1)));
                        QuestMachine.Instance.LastNPCClicked = npc;
                    }
                    else
                        quest.StartTask(new Symbol(task));
                    Log("{0} step {1} set", name, task);
                    yield return Watch(name, task, quest, StepSeconds);
                    if (clicker != null)
                        Destroy(clicker);
                    Log("{0} step {1} result: {2}{3}", name, task, Diff(quest, was), t == null || t.IsTriggered ? "" : ", the stage cleared this task again");
                    foreach (ulong uid in QuestMachine.Instance.GetAllQuests().Where(u => !quests.Contains(u)))
                        Log("{0} step {1} started quest {2}", name, task, QuestMachine.Instance.GetQuest(uid).QuestName);
                    foreach (string e in errors.Take(3))
                        Log("{0} step {1} ERROR {2}", name, task, e.Length > 240 ? e.Substring(0, 240) : e);
                }
                // Timers a step started (a clock of a game minute or two) and the 'when' tasks after them.
                var before = Snapshot(quest);
                errors.Clear();
                if (!quest.QuestTombstoned)
                    yield return Watch(name, "settle", quest, SettleSeconds);
                Log("{0} steps settle: {1}", name, Diff(quest, before));
                foreach (string e in errors.Take(3))
                    Log("{0} steps settle ERROR {1}", name, e.Length > 240 ? e.Substring(0, 240) : e);
            }
            finally
            {
                Application.logMessageReceived -= onLog;
            }
        }

        const float StepSeconds = 3f;
        const float SettleSeconds = 8f;   // a 1 game minute clock is 5 s at Daggerfall's time scale
        const float VideoSeconds = 120f;

        // Lets the quest machine run, closing message boxes and logging every window; waits out videos and quest moves.
        IEnumerator Watch(string name, string task, Quest quest, float seconds)
        {
            var seen = new HashSet<string>();
            float until = Time.realtimeSinceStartup + seconds;
            float videoSince = -1, moveSince = -1;
            while (Time.realtimeSinceStartup < until)
            {
                var top = DaggerfallUI.UIManager.TopWindow;
                if (top is UserInterfaceWindows.DaggerfallVidPlayerWindow)
                {
                    if (videoSince < 0)
                    {
                        videoSince = Time.realtimeSinceStartup;
                        Log("{0} step {1} video window opened", name, task);
                    }
                    until = Mathf.Max(until, Mathf.Min(videoSince + VideoSeconds, Time.realtimeSinceStartup + 1f));
                }
                else if (videoSince >= 0)
                {
                    Log("{0} step {1} video window closed after {2:F1} s", name, task, Time.realtimeSinceStartup - videoSince);
                    videoSince = -1;
                }
                if (bridge.PositionSync.QuestMoveHold)
                {
                    if (moveSince < 0)
                    {
                        moveSince = Time.realtimeSinceStartup;
                        Log("{0} step {1} quest move: Doom following", name, task);
                    }
                    until = Mathf.Max(until, Mathf.Min(moveSince + MoveSeconds, Time.realtimeSinceStartup + 1f));
                }
                else if (moveSince >= 0)
                {
                    Log("{0} step {1} quest move: hold released after {2:F1} s, inside {3} at {4}", name, task, Time.realtimeSinceStartup - moveSince,
                        GameManager.Instance.PlayerEnterExit.IsPlayerInside, GameManager.Instance.PlayerGPS.CurrentLocation.Name);
                    moveSince = -1;
                }
                if (top != null && !(top is UserInterfaceWindows.DaggerfallHUD) && !(top is UserInterfaceWindows.DaggerfallVidPlayerWindow))
                {
                    if (seen.Add(top.GetType().Name))
                        Log("{0} step {1} opened window {2}", name, task, top.GetType().Name);
                    DaggerfallUI.UIManager.PopWindow();
                }
                yield return null;
            }
            if (videoSince >= 0)
                Log("{0} step {1} VIDEO STILL OPEN after {2:F0} s", name, task, Time.realtimeSinceStartup - videoSince);
            if (moveSince >= 0)
                Log("{0} step {1} QUEST MOVE STILL HELD after {2:F0} s", name, task, Time.realtimeSinceStartup - moveSince);
        }

        sealed class State
        {
            public HashSet<string> set, carried, hidden;
            public int log;
        }

        static State Snapshot(Quest quest)
        {
            var items = GameManager.Instance.PlayerEntity.Items;
            var state = new State { set = new HashSet<string>(), carried = new HashSet<string>(), hidden = new HashSet<string>() };
            // A tombstoned quest may have disposed resources; each part is read on its own so one cannot stop the test.
            try { state.set.UnionWith(quest.GetTaskStates().Where(t => t.set && t.symbol != null).Select(t => t.symbol.Name)); } catch (Exception) { }
            try
            {
                state.carried.UnionWith(quest.GetAllResources(typeof(Item)).Cast<Item>()
                    .Where(i => i != null && i.Symbol != null && i.DaggerfallUnityItem != null && items.Contains(i.DaggerfallUnityItem)).Select(i => i.Symbol.Original));
            }
            catch (Exception) { }
            try { state.hidden.UnionWith(quest.GetAllResources(typeof(Person)).Cast<Person>().Where(p => p != null && p.Symbol != null && p.IsHidden).Select(p => p.Symbol.Original)); } catch (Exception) { }
            try { state.log = quest.GetLogMessages().Length; } catch (Exception) { }
            return state;
        }

        static string Diff(Quest quest, State was)
        {
            State now = Snapshot(quest);
            Func<HashSet<string>, HashSet<string>, string> plus = (a, b) => string.Join(" ", a.Where(x => !b.Contains(x)).ToArray());
            return string.Format("tasks +[{0}] -[{1}], carried +[{2}] -[{3}], hidden +[{4}] -[{5}], log entries {6}->{7}, quest ended {8}",
                plus(now.set, was.set), plus(was.set, now.set), plus(now.carried, was.carried), plus(was.carried, now.carried),
                plus(now.hidden, was.hidden), plus(was.hidden, now.hidden), was.log, now.log, quest.QuestTombstoned);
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
