// Doomerfall test only.
// -dfquestfoetest [QUEST[:_place_]]: once the player has stood in a town building with the HUD up for a few seconds, starts a quest
// there. With no QUEST it is a small test quest: its foe _scorp_ (a giant scorpion) is put at a quest marker in this
// building, and its start-up runs 'create foe _amb_' (a giant rat ambush) near the player. With a QUEST name (for example
// M0C00Y11 or B0C00Y13) it is that shipped quest, unchanged, except that its Place _place_ (default _house_) is this building (or, with a
// QUEST name, the dungeon the player is in), with two markers in front of the player, so its own 'place foe', 'create npc', 'pc at' and 'create foe' run here. If a quest of
// that name is already running (a loaded save), nothing is started and that quest is watched.
// QUEST:remote starts the shipped quest unchanged in this building (its giver an NPC here), for a run that travels to its places.
// A quest with no Place (C0B10Y07), or QUEST:outdoors (a letter that needs the town street), starts outdoors, its 'create foe' odds raised to 100% a minute so the run sees one.
// If the quest has a Questor, an NPC of this building is clicked first, so that NPC is the quest giver.
// -dfquestturnin TASK[+_item_]: once TASK is set (and the player carries that quest item), the quest giver is used as Doom's Use does it (or clicked directly when no
// such NPC is loaded). -dfquestremove _foe_: once Doom has had that foe for a while, it is hidden as 'remove foe' does.
// -dfquestprompt: a quest's Yes/No prompt gets Yes (the player's choice) before the stuck-box close.
// -dfquestuse _person_[,_person_...]: each of these quest people is used as Doom's Use does it, once, after it has
// stood in this building or dungeon with the HUD up for 3 s (a rescue's captive, a delivery's contact).
// -dfquestset _task_[,_task_...]: 5 s after the quest starts, that task is set (for a step the run cannot play, such as a click on
// an NPC elsewhere in town followed by a timer).
// Doom should spawn each foe as a mook pack (DoomerfallMonsters). The test logs each foe's kills and the quest's
// triggered tasks. With the test quest, once both foes are killed it writes and reads back the monster ledger and asks
// Doom for the list again, so a run shows the deaths persist.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestFoeTest : MonoBehaviour
    {
        const float ArmAfter = 3f, BoxStuckAfter = 2f;
        static readonly string[] Source =
        {
            "Quest: QFTEST01",
            "DisplayName: Quest foe test",
            "QRC:",
            "",
            "QBN:",
            "Place _here_ local house",
            "Foe _scorp_ is Giant_scorpion",
            "Foe _amb_ is Giant_rat",
            "",
            "--\tQuest start-up:",
            "\tcreate foe _amb_ every 1 minutes 1 times with 100% success",
            "",
            "_scorpdead_ task:",
            "\tkilled _scorp_",
            "",
            "_ambdead_ task:",
            "\tkilled 1 _amb_",
        };

        DoomerfallBridge bridge;
        string questName, placeName = "_house_", turnInTask, removeFoe, setTask, placeLine;
        readonly List<string> useLeft = new List<string>();
        float useAt = -1;
        bool outdoors, turnedIn, removed, keepBoxes, promptYes, taskSet;
        float turnInAt = -1, removeAt = -1, setAt = -1;
        StaticNPC giver;
        Quest quest;
        float hudSince = -1, boxSince = -1;
        int step;
        string last;

        internal void Init(DoomerfallBridge owner)
        {
            bridge = owner;
            string[] args = Environment.GetCommandLineArgs();
            keepBoxes = Array.IndexOf(args, "-dfquestkeepboxes") >= 0;   // a demo: the player reads and closes them
            turnInTask = Option(args, "-dfquestturnin");
            removeFoe = Option(args, "-dfquestremove");
            setTask = Option(args, "-dfquestset");
            placeLine = Option(args, "-dfquestplace");   // "_sym_ local house2": the test copy's Place _sym_ becomes that (a town lacking the quest's building type)
            if (Option(args, "-dfquestuse") != null)
                useLeft.AddRange(Option(args, "-dfquestuse").Split(','));
            promptYes = Array.IndexOf(args, "-dfquestprompt") >= 0;
            if (Option(args, "-dfquestholdseconds") != null)   // a quest move's hold runs out this soon (timeout path)
                DoomerfallQuestStandIns.HoldSeconds = float.Parse(Option(args, "-dfquestholdseconds"), System.Globalization.CultureInfo.InvariantCulture);
            int at = Array.IndexOf(args, "-dfquestfoetest");
            if (at < 0 || at + 1 >= args.Length || args[at + 1].StartsWith("-"))
                return;
            string[] parts = args[at + 1].Split(':');   // QUEST or QUEST:_place_
            questName = parts[0].ToUpperInvariant();
            offer = parts.Length > 1 && parts[1] == "offer";
            if (parts.Length > 1 && !offer)
                placeName = parts[1];
        }

        // QUEST:offer (DoomerfallQuestOfferTest.cs): the quest is taken from a Mages Guild's real offer window instead.
        bool offer;
        int offerStep, npcTry;
        float offerAt;
        bool AcceptedOffer()
        {
            Quest started = DoomerfallQuestOfferTest.Step(bridge, questName, ref offerStep, ref npcTry, ref offerAt);
            if (started == null)
                return false;
            quest = started;
            step = 1;
            return true;
        }

        static string Option(string[] args, string name)
        {
            int at = Array.IndexOf(args, name);
            return at >= 0 && at + 1 < args.Length ? args[at + 1] : null;
        }

        void Update()
        {
            if (!GameManager.HasInstance || !DaggerfallUI.Instance || step > 2)
                return;
            if (offer && step == 0)
            {
                AcceptedOffer();
                return;
            }
            if (!keepBoxes)
            {
                // A town session (-dfsynctest) never opens Doom's menus, so Doom's DFB_UI_LOOT answer to a pile's Use is
                // stood in for here: Daggerfall's own activation then opens the pile's window, as in play.
                if (outdoors && DaggerfallUI.UIManager.TopWindow is DaggerfallHUD && FindObjectOfType<DoomerfallItems>() is DoomerfallItems items)
                    items.OpenWindow();
                CloseStuckBox();
            }
            if (step == 0)
                Arm();
            else
                Watch();
        }

        // Daggerfall's own popups (for example a house's 'Someone calls out, "Come in."' on entering) pause it, and Doom
        // cannot show them, so the paired game waits for ever. The test closes one that stays open, and logs it.
        void CloseStuckBox()
        {
            // Offer mode: also the guild window that Use on a guild quest giver opens (the player's Exit).
            UserInterface.UserInterfaceWindow box = DaggerfallUI.UIManager.TopWindow as DaggerfallMessageBox;
            if (box == null && offer)
                box = DaggerfallUI.UIManager.TopWindow as DaggerfallGuildServicePopupWindow;
            if (box == null)
                box = DaggerfallUI.UIManager.TopWindow as DaggerfallInventoryWindow;   // a reward ('give pc'): the player's Exit
            if (box == null)
            {
                boxSince = -1;
                return;
            }
            if (boxSince < 0)
                boxSince = Time.unscaledTime;
            if (Time.unscaledTime - boxSince < BoxStuckAfter)
                return;
            if (promptYes && box is DaggerfallMessageBox)
            {
                bridge.LogLine("questfoetest: pressing Yes on the box:" + BoxText());
                typeof(DaggerfallMessageBox).GetMethod("RaiseOnButtonClickEvent", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)
                    .Invoke(box, new object[] { box, DaggerfallMessageBox.MessageBoxButtons.Yes });
            }
            boxSince = -1;
            if (DaggerfallUI.UIManager.TopWindow != box)
                return;
            DaggerfallInventoryWindow loot = box as DaggerfallInventoryWindow;
            if (loot != null && loot.LootTarget != null && loot.LootTarget.Items.Count > 0)
            {
                // A pile's window opened by Doom's Use: the player takes everything, then Exit.
                bridge.LogLine(string.Format("questfoetest: taking {0} item(s) from pile {1:x}: {2}", loot.LootTarget.Items.Count, loot.LootTarget.LoadID, loot.LootTarget.Items.GetItem(0).LongName));
                GameManager.Instance.PlayerEntity.Items.TransferAll(loot.LootTarget.Items);
            }
            bridge.LogLine("questfoetest: message box open for " + BoxStuckAfter + " s, closed by the test:" + BoxText());
            box.CloseWindow();
            boxSince = -1;
        }

        void Arm()
        {
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            bool dungeon = questName != null && enter.IsPlayerInsideDungeon && enter.Dungeon;
            outdoors = questName != null && (placeName == "outdoors" || placeName == "_house_" && !QuestMachine.Instance.GetQuestSourceText(questName).Any(l => l.StartsWith("Place ")));
            if (!(outdoors ? !enter.IsPlayerInside : dungeon || enter.IsPlayerInsideBuilding && enter.Interior) || !(DaggerfallUI.UIManager.TopWindow is DaggerfallHUD) || !GetComponent<DoomerfallPositionSync>().InGame)
            {
                hudSince = -1;
                return;
            }
            if (hudSince < 0)
                hudSince = Time.unscaledTime;
            if (Time.unscaledTime - hudSince < ArmAfter)
                return;
            step = 1;
            if (questName != null)
            {
                ulong[] running = QuestMachine.Instance.FindQuests(questName, true);
                if (running != null && running.Length > 0)
                {
                    quest = QuestMachine.Instance.GetQuest(running[0]);
                    bridge.LogLine(string.Format("questfoetest: watching running {0} uid {1}", quest.QuestName, quest.UID));
                    return;
                }
            }
            giver = enter.IsPlayerInsideBuilding ? enter.Interior.GetComponentsInChildren<StaticNPC>().FirstOrDefault() : null;
            if (giver)
            {
                QuestMachine.Instance.LastNPCClicked = giver;
                bridge.LogLine("questfoetest: quest giver is " + giver.DisplayName);
            }
            quest = questName == null
                ? QuestMachine.Instance.ParseQuest("QFTEST01", Source)
                : QuestMachine.Instance.ParseQuest(questName, QuestMachine.Instance.GetQuestSourceText(questName)
                    // A dungeon has no house to resolve; the Place is moved here below anyway.
                    .Select(l => dungeon && l.StartsWith("Place " + placeName + " ") ? "Place " + placeName + " remote dungeon" : l)
                    .Select(l => placeLine != null && l.StartsWith("Place " + placeLine.Split(' ')[0] + " ") ? "Place " + placeLine : l)
                    .Select(l => outdoors ? System.Text.RegularExpressions.Regex.Replace(System.Text.RegularExpressions.Regex.Replace(l, @"every \d+ minutes", "every 1 minutes"), @"with \d+% success", "with 100% success") : l).ToArray());
            if (quest == null)
            {
                bridge.LogLine("questfoetest: could not parse " + questName);
                step = 3;
                return;
            }
            if (outdoors || placeName == "remote")   // QUEST:remote: every Place stays where the quest chose it (real travel)
            {
                QuestMachine.Instance.StartQuest(quest);
                bridge.LogLine(string.Format("questfoetest: started {0} uid {1} {2}", quest.QuestName, quest.UID, outdoors ? "outdoors" : "with its own places"));
                return;
            }
            Place place = questName == null ? quest.GetPlace(new Symbol("_here_")) : quest.GetPlace(new Symbol(placeName));
            Transform player = GameManager.Instance.PlayerObject.transform;
            Transform space = dungeon ? enter.Dungeon.transform : enter.Interior.transform;
            float half = player.GetComponent<CharacterController>().height / 2f;
            Vector3 at = space.InverseTransformPoint(player.position + player.forward * 1.5f - Vector3.up * half);
            Vector3 aside = space.InverseTransformPoint(player.position + player.forward * 1.5f + player.right * 1f - Vector3.up * half);
            int map = GameManager.Instance.PlayerGPS.CurrentMapID, building = dungeon ? 0 : enter.BuildingDiscoveryData.buildingKey;
            SiteTypes type = dungeon ? SiteTypes.Dungeon : SiteTypes.Building;
            SiteDetails site = place.SiteDetails;
            site.questUID = quest.UID;
            site.siteType = type;
            site.mapId = map;
            site.buildingKey = building;
            if (!dungeon)
                site.buildingName = enter.BuildingDiscoveryData.displayName;
            if (questName == null)
            {
                site.selectedMarker = new QuestMarker
                {
                    questUID = quest.UID, placeSymbol = place.Symbol, markerType = MarkerTypes.QuestSpawn,
                    targetResources = new List<Symbol> { new Symbol("_scorp_") }, flatPosition = at, buildingKey = building,
                };
                site.questSpawnMarkers = null;
            }
            else
            {
                // A site's real markers come from its layout; this one's are two spots in front of the player.
                site.questSpawnMarkers = new[] { Marker(place, MarkerTypes.QuestSpawn, at, building) };
                site.questItemMarkers = new[] { Marker(place, MarkerTypes.QuestItem, aside, building) };
                site.selectedMarker = site.questSpawnMarkers[0];
                site.selectedQuestSpawnMarker = site.selectedQuestItemMarker = 0;
            }
            place.SiteDetails = site;
            QuestMachine.Instance.StartQuest(quest);
            QuestMachine.Instance.AddSiteLink(new SiteLink { questUID = quest.UID, placeSymbol = place.Symbol, siteType = type, mapId = map, buildingKey = building });
            bridge.LogLine(string.Format("questfoetest: started {0} uid {1} in {6} {2} of map {3}, place {4} marker at {5}", quest.QuestName, quest.UID, building, map, place.Symbol.Name, at, type));
        }

        static QuestMarker Marker(Place place, MarkerTypes type, Vector3 at, int building)
        {
            return new QuestMarker { questUID = place.ParentQuest.UID, placeSymbol = place.Symbol, markerType = type, flatPosition = at, buildingKey = building };
        }

        void Watch()
        {
            TurnIn();
            UsePerson();
            Remove();
            SetTask();
            List<string> parts = new List<string>();
            foreach (Foe foe in quest.GetAllResources(typeof(Foe)).Cast<Foe>())
                parts.Add(foe.Symbol.Name + " kills " + foe.KillCount);
            foreach (Quest.TaskState task in quest.GetTaskStates())
                if (task.set && task.symbol != null)
                    parts.Add(task.symbol.Name + " triggered");
            // The gates DoomerfallMonsters.Update passes before it lists a place, so a run shows which one held it back.
            DoomerfallPositionSync sync = GetComponent<DoomerfallPositionSync>();
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            string gates = sync == null ? "no sync" : string.Format("load {0} in game {1} peer context {2} target {3} space {4} building {5} dungeon {6} window {7} df map {8} {9} hold {10}",
                sync.LoadRunning, sync.InGame, peer.worldContext, peer.spaceTarget, sync.ItemSpace(ref peer) != null, enter.IsPlayerInsideBuilding, enter.IsPlayerInsideDungeon,
                DaggerfallUI.UIManager.TopWindow == null ? "none" : DaggerfallUI.UIManager.TopWindow.GetType().Name + BoxText(),
                GameManager.Instance.PlayerGPS.CurrentMapID, GameManager.Instance.PlayerGPS.HasCurrentLocation ? GameManager.Instance.PlayerGPS.CurrentLocation.Name : "-", sync.QuestMoveHold);
            string now = string.Format("questfoetest: {0} {1}: {2} (time scale {3}; hour {5}, letter gate {6}; {4})", quest.QuestName,
                quest.QuestComplete ? "complete" : "running", string.Join(", ", parts.ToArray()), Time.timeScale, gates, DaggerfallUnity.Instance.WorldTime.Now.Hour,
                GameManager.Instance.PlayerGPS.IsPlayerInTown(true, true));   // GivePc's 'notify' letters wait for this (and 7:00 to 18:00)
            if (now != last)
            {
                last = now;
                bridge.LogLine(now);
            }
            if (quest.QuestComplete && step == 1 && questName != null)
                step = 3;
            if (questName == null && step == 1 && Triggered("_scorpdead_") && Triggered("_ambdead_"))
            {
                step = 2;
                DoomerfallMonsters monsters = GetComponent<DoomerfallMonsters>();
                string folder = Path.Combine(Application.temporaryCachePath, "questfoetest");
                Directory.CreateDirectory(folder);
                monsters.WriteLedger(folder);
                monsters.ReadLedger(folder);   // logs "ledger restored with N deaths" and lists the place again
                bridge.LogLine("questfoetest: ledger written and read back");
                step = 3;
            }
        }

        bool waitLogged;

        void TurnIn()
        {
            // TASK+_item_: also wait until the player carries that quest item (taken from a drop pile first).
            string[] turnIn = turnInTask == null ? null : turnInTask.Split('+');
            if (turnInTask == null || turnedIn || quest.QuestComplete || !Triggered(turnIn[0]) || !(DaggerfallUI.UIManager.TopWindow is DaggerfallHUD))
                return;
            if (turnIn.Length > 1 && !GameManager.Instance.PlayerEntity.Items.Contains(quest.GetItem(new Symbol(turnIn[1]))))
                return;
            if (turnInAt < 0)
                turnInAt = Time.unscaledTime + 3f;
            if (Time.unscaledTime < turnInAt)
                return;
            Person person = quest.GetAllResources(typeof(Person)).Cast<Person>().FirstOrDefault(p => p.IsQuestor)
                ?? quest.GetPerson(new Symbol("_qgiver_")) ?? quest.GetPerson(new Symbol("_questgiver_"));
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            StaticNPC npc = !enter.IsPlayerInsideBuilding || person == null || !person.IsQuestor ? null
                : enter.Interior.GetComponentsInChildren<StaticNPC>().FirstOrDefault(n => QuestMachine.Instance.IsNPCDataEqual(n.Data, person.QuestorData));
            if ((offer || placeName == "remote") && !npc)
            {
                if (enter.IsPlayerInsideBuilding && !waitLogged)
                {
                    waitLogged = true;
                    bridge.LogLine(string.Format("questfoetest: waiting for the giver {0} (questor {1}); NPCs here: {2}", person != null ? person.DisplayName : "none", person != null && person.IsQuestor,
                        string.Join(", ", enter.Interior.GetComponentsInChildren<StaticNPC>(true).Select(n => n.DisplayName + (n.gameObject.activeInHierarchy ? "" : " (inactive)")).ToArray())));
                }
                return;   // the player walks (or travels) back to the quest giver
            }
            turnedIn = true;
            bridge.LogLine(string.Format("questfoetest: turn in at {0} (fade {1})", npc ? "NPC " + npc.DisplayName + " by Use" : "a direct click, no quest giver loaded",
                DaggerfallUI.Instance.FadeBehaviour.FadeInProgress));
            if (npc)
                GameManager.Instance.PlayerActivate.DoomerfallUseNpc(npc, PlayerActivateModes.Grab, 1f);
            else if (person != null)
                person.SetPlayerClicked();
        }

        void UsePerson()
        {
            if (useLeft.Count == 0 || quest.QuestComplete || !(DaggerfallUI.UIManager.TopWindow is DaggerfallHUD))
            {
                useAt = -1;
                return;
            }
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            Transform space = enter.IsPlayerInsideDungeon && enter.Dungeon ? enter.Dungeon.transform : enter.IsPlayerInsideBuilding && enter.Interior ? enter.Interior.transform : null;
            StaticNPC npc = space == null ? null : space.GetComponentsInChildren<QuestResourceBehaviour>()
                .Where(b => b.QuestUID == quest.UID && b.TargetSymbol != null && b.TargetSymbol.Equals(new Symbol(useLeft[0])))
                .Select(b => b.GetComponent<StaticNPC>()).FirstOrDefault(n => n);
            if (!npc)
            {
                useAt = -1;
                return;
            }
            if (useAt < 0)
                useAt = Time.unscaledTime + 3f;
            if (Time.unscaledTime < useAt)
                return;
            bridge.LogLine(string.Format("questfoetest: use {0} ({1}) by Use", useLeft[0], npc.DisplayName));
            useLeft.RemoveAt(0);
            useAt = -1;
            GameManager.Instance.PlayerActivate.DoomerfallUseNpc(npc, PlayerActivateModes.Grab, 1f);
        }

        void SetTask()
        {
            if (setTask == null || taskSet)
                return;
            if (setAt < 0)
                setAt = Time.unscaledTime + 5f;
            if (Time.unscaledTime < setAt)
                return;
            taskSet = true;
            foreach (string task in setTask.Split(','))   // several, in order: _a_,_b_
                quest.StartTask(new Symbol(task));
            bridge.LogLine("questfoetest: set task " + setTask);
        }

        void Remove()
        {
            if (removeFoe == null || removed)
                return;
            bool end = removeFoe.StartsWith("end:");   // end:_foe_ ends the whole quest once Doom has that foe
            Foe foe = quest.GetFoe(new Symbol(end ? removeFoe.Substring(4) : removeFoe));
            DoomerfallMonsters monsters = GetComponent<DoomerfallMonsters>();
            if (foe == null || !monsters.HasListed(foe))
                return;
            if (removeAt < 0)
                removeAt = Time.unscaledTime + 4f;
            if (Time.unscaledTime < removeAt)
                return;
            removed = true;
            if (end)
                quest.EndQuest();
            else
                foe.IsHidden = true;
            bridge.LogLine("questfoetest: removed foe " + removeFoe);
        }

        // What an open message box says, so a run shows which window holds Daggerfall paused.
        static string BoxText()
        {
            DaggerfallMessageBox box = DaggerfallUI.UIManager.TopWindow as DaggerfallMessageBox;
            if (box == null)
                return "";
            var field = typeof(DaggerfallMessageBox).GetField("label", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            var label = field == null ? null : field.GetValue(box) as UserInterface.MultiFormatTextLabel;
            return label == null ? "" : " '" + string.Join(" ", label.TextLabels.Select(t => t.Text).ToArray()) + "'";
        }

        bool Triggered(string symbol)
        {
            Task task = quest.GetTask(new Symbol(symbol));
            return task != null && task.IsTriggered;
        }
    }
}
