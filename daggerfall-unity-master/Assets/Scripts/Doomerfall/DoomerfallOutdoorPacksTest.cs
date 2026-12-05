// Doomerfall test only (-dfgridpacktest wild|town|load): once the player has been outdoors 15 s, replaces the grid with
// one pack (DoomerfallOutdoorPacks.TestSource) whose id is the player's cell, standing 400 units east of the player, so
// the paired harness (tools/outdoor_packs/gridpacks.zs) finds exactly one pack. Then moves the clock on a fixed schedule:
//   wild: 17:30 at once, 18:15 after 40 s (crosses 18:00).
//   load: the same pack (the save's spot gives the same cell); 6:15 after 40 s (crosses 6:00).
//   town: a town pack (out only at night): 5:30 at once, 6:10 after 40 s (dawn), 18:30 after 70 s (the next night).
// Starts itself from the flag; no game class calls it.

using System;
using System.Collections.Generic;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallOutdoorPacksTest : MonoBehaviour
    {
        string mode;
        float outsideSince = -1;
        int step;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfgridpacktest");
            if (at < 0)
                return;
            GameObject go = new GameObject("DoomerfallOutdoorPacksTest");
            DontDestroyOnLoad(go);
            DoomerfallOutdoorPacksTest test = go.AddComponent<DoomerfallOutdoorPacksTest>();
            test.mode = at + 1 < args.Length ? args[at + 1] : "wild";
            DoomerfallOutdoorPacks.TestSource = (into, night) => { };   // no real packs: only the test pack, from step 1
            Serialization.SaveLoadManager.OnLoad += save => { test.outsideSince = -1; test.step = 0; };   // the schedule restarts after a load
        }

        void Update()
        {
            if (!GameManager.HasInstance || GameManager.Instance.PlayerEntity == null || !GameManager.Instance.PlayerGPS || !GameManager.Instance.PlayerEnterExit)
                return;
            GameManager game = GameManager.Instance;
            if (game.PlayerEnterExit.IsPlayerInside)
            {
                outsideSince = -1;
                return;
            }
            if (outsideSince < 0)
                outsideSince = Time.unscaledTime;
            float t = Time.unscaledTime - outsideSince;
            if (step == 0 && t >= 15)
            {
                step = 1;
                int cell = DoomerfallOutdoorPacks.Cell;
                double wx = game.PlayerGPS.WorldX + 400, wz = game.PlayerGPS.WorldZ;
                DoomerfallOutdoorPacks.Pack pack = new DoomerfallOutdoorPacks.Pack
                {
                    cx = (long)Math.Floor(wx / cell), cz = (long)Math.Floor(wz / cell), wx = wx, wz = wz, town = mode == "town",
                };
                DoomerfallOutdoorPacks.TestSource = (List<DoomerfallOutdoorPacks.Pack> into, bool night) =>
                {
                    if (!pack.town || night)
                        into.Add(pack);
                };
                Debug.Log(string.Format("gridpacktest: one {0} pack, cell {1},{2}, at {3:F0},{4:F0}", pack.town ? "town" : "wild", pack.cx, pack.cz, wx, wz));
                if (mode == "wild")
                    SetClock(17 * 60 + 30);
                else if (mode == "town")
                    SetClock(5 * 60 + 30);
            }
            else if (step == 1 && t >= 55)
            {
                step = 2;
                if (mode == "wild")
                    SetClock(18 * 60 + 15);
                else if (mode == "load")
                    SetClock(6 * 60 + 15);
                else if (mode == "town")
                    SetClock(6 * 60 + 10);
            }
            else if (step == 2 && t >= 85 && mode == "town")
            {
                step = 3;
                SetClock(18 * 60 + 30);
            }
        }

        static void SetClock(int minuteOfDay)
        {
            uint now = DaggerfallUnity.Instance.WorldTime.DaggerfallDateTime.ToClassicDaggerfallTime();
            int from = (int)(now % 1440);
            DaggerfallUnity.Instance.WorldTime.Now.RaiseTime(((minuteOfDay - from + 1440) % 1440) * 60);
            Debug.Log(string.Format("gridpacktest: clock {0:D2}:{1:D2} -> {2:D2}:{3:D2}", from / 60, from % 60, minuteOfDay / 60, minuteOfDay % 60));
        }
    }
}
