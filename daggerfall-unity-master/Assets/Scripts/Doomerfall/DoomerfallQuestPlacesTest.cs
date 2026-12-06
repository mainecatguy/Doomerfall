// Doomerfall test only. -dfquestplaces: every running quest's building Places (and the building the player is in),
// with the building's index in the converted town map's door list (DDDOORS kind 0 target = SpaceBase + group * 1024 +
// index, CityExport.AddBlock counts a location's buildings block by block, y then x, then by record). A route script
// (tools/quest_people/) reads these lines to walk the player to the right door.

using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestPlacesTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        string last;
        float next;

        internal static void Apply(DoomerfallBridge owner)
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfquestplaces") >= 0)
                owner.gameObject.AddComponent<DoomerfallQuestPlacesTest>().bridge = owner;
        }

        void Update()
        {
            if (Time.unscaledTime < next || !GameManager.HasInstance || !QuestMachine.HasInstance)
                return;
            next = Time.unscaledTime + 2f;
            StringBuilder text = new StringBuilder();
            PlayerEnterExit enter = GameManager.Instance.PlayerEnterExit;
            if (enter.IsPlayerInsideBuilding && GameManager.Instance.PlayerGPS.HasCurrentLocation)
                text.AppendFormat("questplaces: player in map {0} building {1} index {2}\n", GameManager.Instance.PlayerGPS.CurrentMapID,
                    enter.BuildingDiscoveryData.buildingKey, Index(GameManager.Instance.PlayerGPS.CurrentLocation, enter.BuildingDiscoveryData.buildingKey));
            foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests())
            {
                Quest quest = QuestMachine.Instance.GetQuest(uid);
                foreach (Place place in quest.GetAllResources(typeof(Place)).Cast<Place>())
                {
                    SiteDetails site = place.SiteDetails;
                    if (site.siteType != SiteTypes.Building)
                        continue;
                    DFLocation location;
                    int index = DaggerfallUnity.Instance.ContentReader.GetLocation(site.regionName, site.locationName, out location) ? Index(location, site.buildingKey) : -1;
                    text.AppendFormat("questplaces: {0} {1} map {2} ({3}) building {4} index {5} '{6}'\n", quest.QuestName, place.Symbol.Name, site.mapId,
                        site.locationName, site.buildingKey, index, site.buildingName);
                }
            }
            string now = text.ToString();
            if (now == last)
                return;
            last = now;
            foreach (string line in now.Split('\n'))
                if (line.Length > 0)
                    bridge.LogLine(line);
        }

        static int Index(DFLocation location, int buildingKey)
        {
            int x, y, record;
            BuildingDirectory.ReverseBuildingKey(buildingKey, out x, out y, out record);
            ContentReader reader = DaggerfallUnity.Instance.ContentReader;
            int width = location.Exterior.ExteriorData.Width, index = 0;
            for (int by = 0; by < location.Exterior.ExteriorData.Height; by++)
                for (int bx = 0; bx < width; bx++)
                {
                    if (bx == x && by == y)
                        return index + record;
                    DFBlock block;
                    if (reader.GetBlock(reader.MapFileReader.GetRmbBlockName(location, bx, by), out block))
                        index += block.RmbBlock.SubRecords.Length;
                }
            return -1;
        }
    }
}
