// Doomerfall test only (-dfquestfoetest QUEST:offer, driven by DoomerfallQuestFoeTest).
// Takes QUEST from a Mages Guild's real offer window: once the player stands in a Mages Guild hall, each of its NPCs is
// used as Doom's Use does it until one opens the guild window with the Quests service; its service button is pressed,
// with Daggerfall's quest list box turned on, QUEST is picked from that list, and Yes is pressed on the offer. The quest's
// remote dungeon is then moved to Privateer's Hold (next to the town the run starts in), with that dungeon's own quest
// markers, so the run can walk there and back instead of travelling.
// Outside, while in a town, it logs each Mages Guild building and the building with key 196864 with their index in the
// town's block order, so the harness can work out the guild's Doom door.

using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Guilds;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallQuestOfferTest
    {
        const BindingFlags Any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
        static int loggedTown;
        static float boxSince = -1;

        // One step of the offer; returns the started quest once it is running.
        internal static Quest Step(DoomerfallBridge bridge, string questName, ref int step, ref int npcTry, ref float at)
        {
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            LogTown(bridge, enter);
            ulong[] running = QuestMachine.Instance.FindQuests(questName, true);
            if (running != null && running.Length > 0)
            {
                Quest quest = QuestMachine.Instance.GetQuest(running[0]);
                bridge.LogLine(string.Format("questfoetest: offer accepted, {0} uid {1} running, giver {2}", quest.QuestName, quest.UID,
                    QuestMachine.Instance.LastNPCClicked ? QuestMachine.Instance.LastNPCClicked.DisplayName : "none"));
                MoveDungeon(bridge, quest);
                return quest;
            }
            switch (step)
            {
                case 0: // In a Mages Guild hall with the HUD up: use the next NPC.
                    if (!enter.IsPlayerInsideBuilding || enter.BuildingDiscoveryData.factionID != (int)FactionFile.FactionIDs.The_Mages_Guild || !(top is DaggerfallHUD))
                    {
                        CloseOther(bridge, top);
                        at = -1;
                        return null;
                    }
                    if (at < 0)
                        at = Time.unscaledTime + 3f;
                    if (Time.unscaledTime < at)
                        return null;
                    StaticNPC[] npcs = enter.Interior.GetComponentsInChildren<StaticNPC>();
                    if (npcTry >= npcs.Length)
                    {
                        bridge.LogLine("questfoetest: offer failed, no NPC of " + npcs.Length + " opened the Quests service");
                        step = 9;
                        return null;
                    }
                    DaggerfallUnity.Settings.GuildQuestListBox = true;   // in memory only: the list the player may pick from
                    bridge.LogLine(string.Format("questfoetest: offer, using NPC {0} {1} (faction {2})", npcTry, npcs[npcTry].DisplayName, npcs[npcTry].Data.factionID));
                    GameManager.Instance.PlayerActivate.DoomerfallUseNpc(npcs[npcTry], PlayerActivateModes.Grab, 1f);
                    npcTry++;
                    step = 1;
                    at = Time.unscaledTime + 3f;
                    return null;
                case 1: // The guild window, if this NPC gives quests.
                    DaggerfallGuildServicePopupWindow guild = top as DaggerfallGuildServicePopupWindow;
                    if (guild != null)
                    {
                        object service = typeof(DaggerfallGuildServicePopupWindow).GetField("service", Any).GetValue(guild);
                        bridge.LogLine("questfoetest: offer, guild window open with service " + service);
                        if ((GuildServices)service == GuildServices.Quests)
                        {
                            Invoke(guild, "ServiceButton_OnMouseClick", null, Vector2.zero);
                            step = 2;
                        }
                        else
                        {
                            guild.CloseWindow();
                            step = 0;
                            at = -1;
                        }
                        return null;
                    }
                    if (Time.unscaledTime > at)
                    {
                        bridge.LogLine("questfoetest: offer, that NPC opened " + (top == null ? "nothing" : top.GetType().Name) + ", closing it");
                        if (!(top is DaggerfallHUD))
                            DaggerfallUI.Instance.PopToHUD();
                        step = 0;
                        at = -1;
                    }
                    return null;
                case 2: // "Getting quests" box, then the list.
                    DaggerfallListPickerWindow picker = top as DaggerfallListPickerWindow;
                    if (top is DaggerfallMessageBox)
                    {
                        ((DaggerfallMessageBox)top).CloseWindow();
                        return null;
                    }
                    if (picker == null)
                        return null;
                    string display = QuestMachine.Instance.GetQuestSourceText(questName).Where(l => l.StartsWith("DisplayName:")).Select(l => l.Substring(12).Trim()).FirstOrDefault();
                    List<string> items = picker.ListBox.ListItems.Select(i => i.textLabel.Text).ToList();
                    int index = items.IndexOf(display);
                    bridge.LogLine(string.Format("questfoetest: offer, quest list has {0} ({1}); {2} '{3}' at {4}", items.Count, string.Join(", ", items.ToArray()), questName, display, index));
                    if (index < 0)
                    {
                        step = 9;
                        return null;
                    }
                    picker.ListBox.SelectedIndex = index;
                    Invoke(picker, "ListBox_OnUseSelectedItem");
                    step = 3;
                    return null;
                case 3: // The offer: Yes.
                    DaggerfallMessageBox box = top as DaggerfallMessageBox;
                    if (box == null)
                        return null;
                    bridge.LogLine("questfoetest: offer box open, pressing Yes");
                    Invoke(box, "RaiseOnButtonClickEvent", box, DaggerfallMessageBox.MessageBoxButtons.Yes);
                    step = 4;
                    return null;
            }
            return null;
        }

        // A message box that is not part of the offer (for example a house's greeting) is closed after 2 s.
        static void CloseOther(DoomerfallBridge bridge, IUserInterfaceWindow top)
        {
            DaggerfallMessageBox box = top as DaggerfallMessageBox;
            if (box == null)
            {
                boxSince = -1;
                return;
            }
            if (boxSince < 0)
                boxSince = Time.unscaledTime;
            if (Time.unscaledTime - boxSince < 2f)
                return;
            bridge.LogLine("questfoetest: offer, closed a message box before the offer");
            box.CloseWindow();
            boxSince = -1;
        }

        static void Invoke(object target, string method, params object[] args)
        {
            target.GetType().GetMethod(method, Any).Invoke(target, args);
        }

        static void LogTown(DoomerfallBridge bridge, PlayerEnterExit enter)
        {
            DFLocation location = GameManager.Instance.PlayerGPS.CurrentLocation;
            if (!location.Loaded || location.MapTableData.MapId == loggedTown || !GameManager.Instance.PlayerGPS.IsPlayerInLocationRect && !enter.IsPlayerInside)
                return;
            BuildingDirectory directory = GameManager.Instance.StreamingWorld.GetCurrentBuildingDirectory();
            if (directory == null || directory.LocationData.MapTableData.MapId != location.MapTableData.MapId)
                return;
            loggedTown = location.MapTableData.MapId;
            int width = location.Exterior.ExteriorData.Width, height = location.Exterior.ExteriorData.Height, index = 0;
            for (int y = 0; y < height; y++)
                for (int x = 0; x < width; x++)
                {
                    DFBlock block;
                    if (!DaggerfallUnity.Instance.ContentReader.GetBlock(location.Exterior.ExteriorData.BlockNames[y * width + x], out block))
                        continue;
                    for (int r = 0; r < block.RmbBlock.SubRecords.Length; r++, index++)
                    {
                        int key = BuildingDirectory.MakeBuildingKey((byte)x, (byte)y, (byte)r);
                        BuildingSummary summary;
                        if (directory.GetBuildingSummary(key, out summary) && (summary.FactionId == (int)FactionFile.FactionIDs.The_Mages_Guild || key == 196864))
                            bridge.LogLine(string.Format("questfoetest: town {0} map {1} building key {2} index {3} type {4} faction {5}", location.Name, loggedTown, key, index, summary.BuildingType, summary.FactionId));
                    }
                }
            bridge.LogLine(string.Format("questfoetest: town {0} map {1} has {2} building records", location.Name, loggedTown, index));
        }

        // The quest picked a random remote dungeon. Moves that Place to Privateer's Hold with its own markers, as the
        // quest's own 'Place ... remote dungeon' would have set it up there, and puts the quest's foes at it again.
        static void MoveDungeon(DoomerfallBridge bridge, Quest quest)
        {
            DFLocation location;
            if (!DaggerfallUnity.Instance.ContentReader.GetLocation("Daggerfall", "Privateer's Hold", out location))
            {
                bridge.LogLine("questfoetest: Privateer's Hold not found");
                return;
            }
            foreach (Place place in quest.GetAllResources(typeof(Place)).Cast<Place>())
            {
                if (place.SiteDetails.siteType != SiteTypes.Dungeon)
                    continue;
                string was = place.SiteDetails.locationName;
                object[] args = { location, null, null };
                typeof(Place).GetMethod("EnumerateDungeonQuestMarkers", Any).Invoke(place, args);
                SiteDetails site = new SiteDetails
                {
                    questUID = quest.UID, siteType = SiteTypes.Dungeon, mapId = location.MapTableData.MapId, locationId = location.Exterior.ExteriorData.LocationId,
                    regionIndex = location.RegionIndex, regionName = location.RegionName, locationName = location.Name,
                    questSpawnMarkers = (QuestMarker[])args[1], questItemMarkers = (QuestMarker[])args[2],
                };
                place.SiteDetails = site;
                foreach (Foe foe in quest.GetAllResources(typeof(Foe)).Cast<Foe>())
                    place.AssignQuestResource(foe.Symbol);
                QuestMachine.Instance.RemoveAllQuestSiteLinks(quest.UID);
                QuestMachine.CreateSiteLink(quest, place.Symbol);
                bridge.LogLine(string.Format("questfoetest: moved {0} from {1} to {2} (map {3}), {4} spawn markers, selected at {5}", place.Symbol.Name, was, location.Name,
                    site.mapId, site.questSpawnMarkers == null ? 0 : site.questSpawnMarkers.Length, place.SiteDetails.selectedMarker.flatPosition));
            }
        }
    }
}
