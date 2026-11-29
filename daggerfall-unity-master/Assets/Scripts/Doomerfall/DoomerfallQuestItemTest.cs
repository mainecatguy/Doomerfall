// Doomerfall test only.
// -dfquestitemtest QUEST:_place_ [-dfquestitemmarker N] [-dfquestitemturnin]: once the player has stood in a town
// building or dungeon with the HUD up for a few seconds, starts that shipped quest (for example O0B10Y05:_townhouse_ or
// N0C00Y11:_dungeon_), unchanged except that its Place is the current building or dungeon, with that place's own real
// quest item markers (N picks one). Doom should show the item there and Use should take it. The test logs the item's
// state, the inventory, the gold and the quest's triggered tasks, and with -dfquestitemturnin clicks the questor a few
// seconds after the item reaches the inventory. If a quest of that name is already running (a loaded save), it only
// watches it. Message boxes that stay open are logged and closed.

using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestItemTest : MonoBehaviour
    {
        const float ArmAfter = 8f, StuckAfter = 2f, TurnInAfter = 6f;

        DoomerfallBridge bridge;
        string questName, placeName;
        bool turnIn, armed;
        int markerIndex;
        Quest quest;
        float hudSince = -1, fadeSince = -1, boxSince = -1, carriedSince = -1;
        string last;

        internal void Init(DoomerfallBridge owner)
        {
            bridge = owner;
            string[] args = Environment.GetCommandLineArgs();
            string[] parts = args[Array.IndexOf(args, "-dfquestitemtest") + 1].Split(':');
            questName = parts[0].ToUpperInvariant();
            placeName = parts[1];
            int at = Array.IndexOf(args, "-dfquestitemmarker");
            if (at >= 0)
                markerIndex = int.Parse(args[at + 1]);
            turnIn = Array.IndexOf(args, "-dfquestitemturnin") >= 0;
        }

        void Update()
        {
            if (!GameManager.HasInstance || !DaggerfallUI.Instance)
                return;
            Unstick();
            if (!armed)
                Arm();
            else if (quest != null)
                Watch();
        }

        // Minimized runs can leave a HUD fade stuck, and Doom cannot always close Daggerfall's popups unattended.
        void Unstick()
        {
            // The demo is played by a person, who reads and closes the boxes.
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfquestitemdemo") >= 0)
                return;
            FadeBehaviour fade = DaggerfallUI.Instance.FadeBehaviour;
            if (!fade.FadeInProgress || SaveLoadManager.Instance.LoadInProgress)
                fadeSince = -1;
            else if (fadeSince < 0)
                fadeSince = Time.unscaledTime;
            else if (Time.unscaledTime - fadeSince > 3f)
            {
                fade.ClearFade();
                fadeSince = -1;
                bridge.LogLine("questitemtest: HUD fade stuck, cleared by the test");
            }
            DaggerfallMessageBox box = DaggerfallUI.UIManager.TopWindow as DaggerfallMessageBox;
            if (box == null)
                boxSince = -1;
            else if (boxSince < 0)
                boxSince = Time.unscaledTime;
            else if (Time.unscaledTime - boxSince > StuckAfter)
            {
                FieldInfo field = typeof(DaggerfallMessageBox).GetField("label", BindingFlags.NonPublic | BindingFlags.Instance);
                var label = field == null ? null : field.GetValue(box) as UserInterface.MultiFormatTextLabel;
                bridge.LogLine("questitemtest: message box closed by the test: " + (label == null ? "" : string.Join(" ", label.TextLabels.Select(t => t.Text).ToArray())));
                box.CloseWindow();
                boxSince = -1;
            }
        }

        void Arm()
        {
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            bool dungeon = enter.IsPlayerInsideDungeon && enter.Dungeon;
            if (!(dungeon || enter.IsPlayerInsideBuilding && enter.Interior) || !(DaggerfallUI.UIManager.TopWindow is DaggerfallHUD) || !GetComponent<DoomerfallPositionSync>().InGame)
            {
                hudSince = -1;
                return;
            }
            if (hudSince < 0)
                hudSince = Time.unscaledTime;
            if (Time.unscaledTime - hudSince < ArmAfter)
                return;
            armed = true;
            ulong[] running = QuestMachine.Instance.FindQuests(questName, true);
            if (running != null && running.Length > 0)
            {
                quest = QuestMachine.Instance.GetQuest(running[0]);
                bridge.LogLine(string.Format("questitemtest: watching running {0} uid {1}", quest.QuestName, quest.UID));
                return;
            }
            quest = QuestMachine.Instance.ParseQuest(questName, QuestMachine.Instance.GetQuestSourceText(questName)
                // A dungeon has no house to resolve, and the reverse; the Place is moved here below anyway.
                .Select(l => l.StartsWith("Place " + placeName + " ") ? "Place " + placeName + (dungeon ? " remote dungeon" : " remote house") : l).ToArray());
            if (quest == null)
            {
                bridge.LogLine("questitemtest: could not parse " + questName);
                return;
            }
            Place place = quest.GetPlace(new Symbol(placeName));
            int map = GameManager.Instance.PlayerGPS.CurrentMapID, building = dungeon ? 0 : enter.BuildingDiscoveryData.buildingKey;
            object[] found;
            if (dungeon)
                found = Enumerate(place, "EnumerateDungeonQuestMarkers", GameManager.Instance.PlayerGPS.CurrentLocation, null, null);
            else
            {
                StaticDoor door = enter.Interior.EntryDoor;
                found = Enumerate(place, "EnumerateBuildingQuestMarkers", DaggerfallUnity.Instance.ContentReader.BlockFileReader.GetBlock(door.blockIndex), door.recordIndex, null, null);
            }
            QuestMarker[] items = found[found.Length - 1] as QuestMarker[];
            if (items == null)
            {
                bridge.LogLine("questitemtest: this place has no quest item marker");
                quest = null;
                return;
            }
            for (int i = 0; i < items.Length; i++)
                items[i].buildingKey = building;
            int pick = markerIndex % items.Length;
            SiteTypes type = dungeon ? SiteTypes.Dungeon : SiteTypes.Building;
            SiteDetails site = place.SiteDetails;
            site.questUID = quest.UID;
            site.siteType = type;
            site.mapId = map;
            site.buildingKey = building;
            if (!dungeon)
                site.buildingName = enter.BuildingDiscoveryData.displayName;
            site.questSpawnMarkers = null;
            site.questItemMarkers = items;
            site.selectedQuestItemMarker = pick;
            site.selectedMarker = items[pick];
            place.SiteDetails = site;
            QuestMachine.Instance.StartQuest(quest);
            QuestMachine.Instance.AddSiteLink(new SiteLink { questUID = quest.UID, placeSymbol = place.Symbol, siteType = type, mapId = map, buildingKey = building });
            bridge.LogLine(string.Format("questitemtest: started {0} uid {1} in {2} {3} of map {4}, item marker {5} of {6}", quest.QuestName, quest.UID, type, building, map, pick, items.Length));
        }

        static object[] Enumerate(Place place, string method, params object[] args)
        {
            typeof(Place).GetMethod(method, BindingFlags.NonPublic | BindingFlags.Instance).Invoke(place, args);
            return args;
        }

        void Watch()
        {
            var player =GameManager.Instance.PlayerEntity;
            List<string> parts = new List<string>();
            bool carried = false;
            foreach (Item item in quest.GetAllResources(typeof(Item)).Cast<Item>())
            {
                bool has = player.Items.Contains(item.DaggerfallUnityItem);
                carried |= has && item.IsHidden;
                QuestResourceBehaviour inScene = item.QuestResourceBehaviour;
                parts.Add(string.Format("{0} '{1}' hidden {2} carried {3} in scene {4}", item.Symbol.Name, item.DaggerfallUnityItem.LongName,
                    item.IsHidden, has, inScene ? (inScene.gameObject.activeSelf ? "active" : "inactive") : "none"));
            }
            foreach (Quest.TaskState task in quest.GetTaskStates())
                if (task.set && task.symbol != null)
                    parts.Add(task.symbol.Name + " triggered");
            string now = string.Format("questitemtest: {0} {1}, success {2}, gold {3}: {4}", quest.QuestName,
                quest.QuestComplete ? "complete" : "running", quest.QuestSuccess, player.GoldPieces, string.Join(", ", parts.ToArray()));
            if (now != last)
            {
                last = now;
                bridge.LogLine(now);
            }
            if (!turnIn || !carried || quest.QuestComplete)
                return;
            if (carriedSince < 0)
                carriedSince = Time.unscaledTime;
            if (Time.unscaledTime - carriedSince < TurnInAfter || !(DaggerfallUI.UIManager.TopWindow is DaggerfallHUD))
                return;
            turnIn = false;
            // Stands for Use on the questor, which the quest NPC work already carries to Daggerfall.
            ((Person)quest.GetResource(new Symbol("_qgiver_"))).SetPlayerClicked();
            bridge.LogLine("questitemtest: clicked the questor");
        }
    }
}
