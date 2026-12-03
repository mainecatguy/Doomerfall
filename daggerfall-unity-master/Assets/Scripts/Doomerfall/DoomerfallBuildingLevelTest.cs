// Doomerfall test only (-dfbuildingleveltest <file>): each time the player is inside a new building, appends one line
// to <file> (and outdoors, a "street" line and Warrior each time the location or its level changes): the building, WorldLevel.Current (what is rolled there), WorldLevel.Danger (what enemies are made at),
// the level DoomerfallShopLevels.ForBuilding gives it, and PASS or FAIL. Then it makes a class enemy (a Warrior) there
// through Daggerfall's own EnemyEntity code, as a quest foe or guard spawned indoors is made, and logs its level, gold
// and the materials of its equipment, PASS when its level is WorldLevel.Danger. Starts itself; no game class calls it.

using System;
using System.IO;
using System.Text;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallBuildingLevelTest : MonoBehaviour
    {
        string file;
        int lastKey = -1, lastMap;
        string lastStreet;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfbuildingleveltest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallBuildingLevelTest");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallBuildingLevelTest>().file = args[at + 1];
        }

        void Update()
        {
            if (!GameManager.HasInstance || !GameManager.Instance.PlayerEnterExit || GameManager.Instance.PlayerGPS == null)
                return;
            PlayerEnterExit enterExit = GameManager.Instance.PlayerEnterExit;
            if (!enterExit.IsPlayerInsideBuilding)
            {
                lastKey = -1;
                if (!enterExit.IsPlayerInside)
                    Street();
                return;
            }
            lastStreet = null;
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            int key = enterExit.BuildingDiscoveryData.buildingKey, map = gps.CurrentLocation.MapTableData.MapId;
            if (key == lastKey && map == lastMap)
                return;
            BuildingDirectory directory = GameManager.Instance.StreamingWorld.GetCurrentBuildingDirectory();
            BuildingSummary summary;
            if (!directory || !directory.GetBuildingSummary(key, out summary))
                return;
            lastKey = key;
            lastMap = map;
            int expected = DoomerfallShopLevels.ForBuilding(directory.LocationData, summary);
            int danger = DoomerfallAreaLevels.ForCurrentDanger();
            int current = WorldLevel.Current, enemies = WorldLevel.Danger;
            // Owner, 2026-11-27: a building's own level is both what is rolled there and what enemies are made at.
            bool pass = (expected > 0 ? current == expected : current == Math.Max(1, danger)) && enemies == current;
            File.AppendAllText(file, string.Format("building {0} / {1}: {2} quality {3} faction {4}: current {5}, danger {6}, ForBuilding {7}, place danger {8}: {9}\n",
                gps.CurrentLocation.RegionName, gps.CurrentLocation.Name, summary.BuildingType, summary.Quality, summary.FactionId,
                current, enemies, expected, danger, pass ? "PASS" : "FAIL"));
            File.AppendAllText(file, Enemy(enemies));
        }

        // Outdoors: the level things roll at and enemies are made at must be the area's, not a building's.
        void Street()
        {
            if (!GameManager.Instance.IsPlayingGame())
                return;
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            int area = DoomerfallAreaLevels.ForCurrentDanger(), current = WorldLevel.Current, enemies = WorldLevel.Danger;
            string where = gps.HasCurrentLocation && gps.IsPlayerInLocationRect ? gps.CurrentLocation.RegionName + " / " + gps.CurrentLocation.Name : "wilderness";
            string line = string.Format("street {0}: current {1}, danger {2}, area level {3}: {4}\n",
                where, current, enemies, area, current == Math.Max(1, area) && enemies == current ? "PASS" : "FAIL");
            if (line == lastStreet)
                return;
            lastStreet = line;
            File.AppendAllText(file, line);
            File.AppendAllText(file, Enemy(enemies));
        }

        // A Warrior made here the way an indoor spawn is made; nothing is placed in the world.
        static string Enemy(int danger)
        {
            MobileEnemy mobile;
            if (!EnemyBasics.GetEnemy(MobileTypes.Warrior, out mobile))
                return "  enemy: no Warrior record\n";
            GameObject holder = new GameObject("Doomerfall building level test enemy");
            holder.SetActive(false);
            EnemyEntity enemy = new EnemyEntity(holder.AddComponent<DaggerfallEntityBehaviour>());
            try
            {
                enemy.SetEnemyCareer(mobile, EntityTypes.EnemyClass);
                StringBuilder gear = new StringBuilder();
                int gold = 0;
                for (int i = 0; i < enemy.Items.Count; i++)
                {
                    DaggerfallUnityItem item = enemy.Items.GetItem(i);
                    if (item.IsOfTemplate(ItemGroups.Currency, (int)Currency.Gold_pieces))
                        gold += item.stackCount;
                    else if (item.ItemGroup == ItemGroups.Weapons || item.ItemGroup == ItemGroups.Armor)
                        gear.Append(' ').Append(item.ItemGroup == ItemGroups.Armor ? ((ArmorMaterialTypes)item.nativeMaterialValue).ToString() : ((WeaponMaterialTypes)item.nativeMaterialValue).ToString());
                }
                return string.Format("  enemy: Warrior level {0} (danger {1}), {2} gold, equipment materials:{3}: {4}\n",
                    enemy.Level, danger, gold, gear.Length > 0 ? gear.ToString() : " none", enemy.Level == danger ? "PASS" : "FAIL");
            }
            finally
            {
                enemy.DetachFromGameEvents();
                Destroy(holder);
            }
        }
    }
}
