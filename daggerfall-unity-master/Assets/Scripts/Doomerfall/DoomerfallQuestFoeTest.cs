// Doomerfall test only.
// -dfquestfoetest: once the player has stood in a town building with the HUD up for a few seconds, starts a small test
// quest there. Its foe _scorp_ (a giant scorpion) is put at a quest marker in this building, as 'place foe' does, and
// its start-up runs 'create foe _amb_' (a giant rat ambush) near the player. Doom should spawn each as a mook pack
// (DoomerfallMonsters). The test logs each foe's kills and whether the quest's 'killed' tasks triggered, and once both
// did, writes and reads back the monster ledger and asks Doom for the list again, so a run shows the deaths persist.

using System.Collections.Generic;
using System.IO;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestFoeTest : MonoBehaviour
    {
        const float ArmAfter = 3f;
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
        Quest quest;
        float hudSince = -1;
        int step;
        string last;

        internal void Init(DoomerfallBridge owner)
        {
            bridge = owner;
        }

        void Update()
        {
            if (!GameManager.HasInstance || !DaggerfallUI.Instance || step > 2)
                return;
            if (step == 0)
                Arm();
            else
                Watch();
        }

        void Arm()
        {
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            if (!enter.IsPlayerInsideBuilding || !enter.Interior || !(DaggerfallUI.UIManager.TopWindow is DaggerfallHUD))
            {
                hudSince = -1;
                return;
            }
            if (hudSince < 0)
                hudSince = Time.unscaledTime;
            if (Time.unscaledTime - hudSince < ArmAfter)
                return;
            step = 1;
            quest = QuestMachine.Instance.ParseQuest("QFTEST01", Source);
            QuestMachine.Instance.StartQuest(quest);
            Place place = quest.GetPlace(new Symbol("_here_"));
            Transform player = GameManager.Instance.PlayerObject.transform;
            Transform space = enter.Interior.transform;
            float half = player.GetComponent<CharacterController>().height / 2f;
            Vector3 at = space.InverseTransformPoint(player.position + player.forward * 1.5f - Vector3.up * half);
            int map = GameManager.Instance.PlayerGPS.CurrentMapID, building = enter.BuildingDiscoveryData.buildingKey;
            SiteDetails site = place.SiteDetails;
            site.questUID = quest.UID;
            site.siteType = SiteTypes.Building;
            site.mapId = map;
            site.buildingKey = building;
            site.selectedMarker = new QuestMarker
            {
                questUID = quest.UID, placeSymbol = place.Symbol, markerType = MarkerTypes.QuestSpawn,
                targetResources = new List<Symbol> { new Symbol("_scorp_") }, flatPosition = at, buildingKey = building,
            };
            site.questSpawnMarkers = null;
            place.SiteDetails = site;
            QuestMachine.Instance.AddSiteLink(new SiteLink { questUID = quest.UID, placeSymbol = place.Symbol, siteType = SiteTypes.Building, mapId = map, buildingKey = building });
            bridge.LogLine(string.Format("questfoetest: started {0} uid {1} in building {2} of map {3}, _scorp_ marker at {4}", quest.QuestName, quest.UID, building, map, at));
        }

        void Watch()
        {
            Foe scorp = quest.GetFoe(new Symbol("_scorp_")), amb = quest.GetFoe(new Symbol("_amb_"));
            bool scorpDone = Triggered("_scorpdead_"), ambDone = Triggered("_ambdead_");
            // QuestMachine.Update skips its tick during a HUD fade or a load, and counts scaled time. If neither lets it
            // run in this minimized session, the test ticks it, and says why, so the foe path can still be checked.
            bool fading = DaggerfallUI.Instance.FadeBehaviour.FadeInProgress;
            if (fading || Time.timeScale == 0)
                QuestMachine.Instance.Tick();
            string now = string.Format("questfoetest: _scorp_ kills {0} task {1}, _amb_ kills {2} task {3} (fade {4}, time scale {5})",
                scorp.KillCount, scorpDone, amb.KillCount, ambDone, fading, Time.timeScale);
            if (now != last)
            {
                last = now;
                bridge.LogLine(now);
            }
            if (step == 1 && scorpDone && ambDone)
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

        bool Triggered(string symbol)
        {
            Task task = quest.GetTask(new Symbol(symbol));
            return task != null && task.IsTriggered;
        }
    }
}
