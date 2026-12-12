// Doomerfall test only (-dfquestdungeonpicktest <dir> [seeds]): checks that a quest's random dungeon pick never chooses
// one of the dungeons with no entrance (DoomerfallNoEntranceDungeons) and otherwise picks as before, then quits.
// Needs no bridge session. Writes <dir>/report.txt, ending in "RESULT PASS" or "RESULT FAIL".
//
// 1. Candidate lists: for every region and every quest dungeon place (dungeon, dungeon0 .. dungeon18), the list the
//    pick chooses from, with the skip and without it. With the skip it must be the old list minus the 28, exactly.
// 2. Real picks: for many seeds and every region, builds "Place _d_ remote <place>" quest resources the same way a
//    quest does, with the skip and without it, and counts what was picked.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestDungeonPickTest : MonoBehaviour
    {
        static readonly string[] PickPlaces = { "dungeon", "dungeon0", "dungeon7", "dungeon18" };

        string dir;
        int seeds = 40;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfquestdungeonpicktest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallQuestDungeonPickTest");
            DontDestroyOnLoad(host);
            DoomerfallQuestDungeonPickTest test = host.AddComponent<DoomerfallQuestDungeonPickTest>();
            test.dir = args[at + 1];
            int n;
            if (at + 2 < args.Length && int.TryParse(args[at + 2], out n))
                test.seeds = n;
        }

        IEnumerator Start()
        {
            float giveUp = Time.realtimeSinceStartup + 60;
            while ((DaggerfallUnity.Instance == null || !DaggerfallUnity.Instance.IsReady || string.IsNullOrEmpty(DaggerfallUnity.Instance.Arena2Path)
                || QuestMachine.Instance == null || GameManager.Instance == null || GameObject.FindGameObjectWithTag("Player") == null)
                && Time.realtimeSinceStartup < giveUp)
                yield return null;
            yield return null;
            Directory.CreateDirectory(dir);
            StringBuilder report = new StringBuilder();
            bool pass = false;
            try
            {
                pass = Run(report);
            }
            catch (Exception e)
            {
                report.AppendLine("error " + e);
            }
            DoomerfallNoEntranceDungeons.TestDisabled = false;
            report.AppendLine(pass ? "RESULT PASS" : "RESULT FAIL");
            File.WriteAllText(Path.Combine(dir, "report.txt"), report.ToString());
            Application.Quit();
        }

        bool Run(StringBuilder report)
        {
            HashSet<int> skipped = new HashSet<int>(DoomerfallNoEntranceDungeons.MapIds);
            MapsFile maps = DaggerfallUnity.Instance.ContentReader.MapFileReader;
            bool pass = true;

            // Every listed id must be a graveyard in the map table, so a wrong id cannot pass silently.
            Dictionary<int, string> graveyardNames = new Dictionary<int, string>();
            int graveyards = 0;
            for (int r = 0; r < maps.RegionCount; r++)
            {
                DFRegion region = maps.GetRegion(r);
                for (int i = 0; i < region.LocationCount; i++)
                {
                    if (region.MapTable[i].LocationType != DFRegion.LocationTypes.Graveyard)
                        continue;
                    graveyards++;
                    if (skipped.Contains(region.MapTable[i].MapId))
                        graveyardNames[region.MapTable[i].MapId] = region.Name + "/" + region.MapNames[i];
                }
            }
            report.AppendFormat("listed no-entrance dungeons {0}, found as graveyards {1}, graveyards in all {2}\n", skipped.Count, graveyardNames.Count, graveyards);
            if (skipped.Count != 28 || graveyardNames.Count != 28)
                pass = false;

            pass &= CheckCandidateLists(report, maps, skipped);
            pass &= CheckPicks(report, skipped);
            return pass;
        }

        bool CheckCandidateLists(StringBuilder report, MapsFile maps, HashSet<int> skipped)
        {
            MethodInfo collect = typeof(Place).GetMethod("CollectDungeonIndicesOfType", BindingFlags.Instance | BindingFlags.NonPublic);
            Place place = new Place(new Quest());
            bool pass = true;
            report.AppendLine("candidate lists (type: before -> after, graveyards after, removed)");
            for (int type = -1; type <= 18; type++)
            {
                int before = 0, after = 0, graveAfter = 0, removed = 0;
                for (int r = 0; r < maps.RegionCount; r++)
                {
                    DFRegion region = maps.GetRegion(r);
                    DoomerfallNoEntranceDungeons.TestDisabled = true;
                    int[] old = (int[])collect.Invoke(place, new object[] { region, type, false });
                    DoomerfallNoEntranceDungeons.TestDisabled = false;
                    int[] now = (int[])collect.Invoke(place, new object[] { region, type, false });
                    int[] expected = old.Where(i => !skipped.Contains(region.MapTable[i].MapId)).ToArray();
                    if (!expected.SequenceEqual(now))
                    {
                        pass = false;
                        report.AppendFormat("  MISMATCH region {0} type {1}\n", region.Name, type);
                    }
                    before += old.Length;
                    after += now.Length;
                    removed += old.Length - now.Length;
                    graveAfter += now.Count(i => region.MapTable[i].LocationType == DFRegion.LocationTypes.Graveyard);
                }
                report.AppendFormat("  {0,3}: {1,5} -> {2,5}, graveyards {3,4}, removed {4}\n", type, before, after, graveAfter, removed);
            }
            return pass;
        }

        bool CheckPicks(StringBuilder report, HashSet<int> skipped)
        {
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            FieldInfo politic = typeof(PlayerGPS).GetField("currentPoliticIndex", BindingFlags.Instance | BindingFlags.NonPublic);
            int regionCount = DaggerfallUnity.Instance.ContentReader.MapFileReader.RegionCount;
            bool pass = true;
            report.AppendFormat("real picks over {0} seeds x {1} regions\n", seeds, regionCount);
            foreach (string placeName in PickPlaces)
            {
                foreach (bool skip in new[] { false, true })
                {
                    DoomerfallNoEntranceDungeons.TestDisabled = !skip;
                    int picks = 0, failed = 0, graves = 0, bad = 0;
                    HashSet<int> distinct = new HashSet<int>();
                    for (int seed = 1; seed <= seeds; seed++)
                    {
                        for (int r = 0; r < regionCount; r++)
                        {
                            politic.SetValue(gps, r + 128);
                            UnityEngine.Random.InitState(seed * 1000 + r);
                            Place place;
                            try
                            {
                                place = new Place(new Quest(), "Place _d_ remote " + placeName);
                            }
                            catch (Exception)
                            {
                                failed++;
                                continue;
                            }
                            int mapId = place.SiteDetails.mapId;
                            picks++;
                            distinct.Add(mapId);
                            DFLocation location;
                            if (DaggerfallUnity.Instance.ContentReader.GetLocation(place.SiteDetails.regionName, place.SiteDetails.locationName, out location)
                                && location.MapTableData.LocationType == DFRegion.LocationTypes.Graveyard)
                                graves++;
                            if (skipped.Contains(mapId))
                                bad++;
                        }
                    }
                    report.AppendFormat("  {0,-10} skip {1,-5}: picks {2,5}, failed {3,5}, distinct {4,5}, graveyards {5,5}, no-entrance picked {6}\n",
                        placeName, skip ? "on" : "off", picks, failed, distinct.Count, graves, bad);
                    if (skip && bad > 0)
                        pass = false;
                }
            }
            DoomerfallNoEntranceDungeons.TestDisabled = false;
            return pass;
        }
    }
}
