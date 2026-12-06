// Doomerfall test only (-dfgridpacktest wild|town|load): once the player has been outdoors 15 s, replaces the grid with
// one pack (DoomerfallOutdoorPacks.TestSource) whose id is the player's cell, standing 400 units east of the player, so
// the paired harness (tools/outdoor_packs/gridpacks.zs) finds exactly one pack. Then moves the clock on a fixed schedule:
//   wild: 17:30 at once, 18:15 after 40 s (crosses 18:00).
//   load: the same pack (the save's spot gives the same cell); 6:15 after 40 s (crosses 6:00).
//   town: a town pack (out only at night): 5:30 at once, 6:10 after 40 s (dawn), 18:30 after 70 s (the next night).
//   herd: a wild pack whose spot moves 2000 units north after 25 s (its herd wanders while the player is away).
//   many: 24 wild packs around the player, wandering north at 50 units a second (the frame time measurement, with
//         -dfarealevel 30); the clock is not moved.
//   real: no test pack (the real grid): logs the nearest real town homes; 23:00 at 5 s, 6:10 at 60 s (dawn), 23:00 at
//         90 s (the next night).
//   realtown: the real grid after a fast travel (-dftraveltest X,Y): the same schedule, counted from the arrival.
// Starts itself from the flag; no game class calls it.

using System;
using System.Collections.Generic;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallOutdoorPacksTest : MonoBehaviour
    {
        string mode;
        float outsideSince = -1, arrivedAt = -1;
        int startPixel = -1;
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
            if (test.mode != "real" && test.mode != "realtown")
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
            if (mode == "realtown" && arrivedAt < 0)
            {
                if (startPixel < 0)
                    startPixel = game.PlayerGPS.CurrentMapPixel.X * 1000 + game.PlayerGPS.CurrentMapPixel.Y;
                if (startPixel == game.PlayerGPS.CurrentMapPixel.X * 1000 + game.PlayerGPS.CurrentMapPixel.Y)
                    return;
                arrivedAt = Time.unscaledTime;
                Debug.Log("gridpacktest: arrived at pixel " + game.PlayerGPS.CurrentMapPixel.X + "," + game.PlayerGPS.CurrentMapPixel.Y);
            }
            if (mode == "realtown")
                t = Time.unscaledTime - arrivedAt - 15;
            if (mode == "real" || mode == "realtown")
            {
                if (step == 0 && t >= 5) { step = 1; LogTownHomes(game.PlayerGPS.WorldX, game.PlayerGPS.WorldZ); SetClock(23 * 60); }
                else if (step == 1 && t >= 60) { step = 2; SetClock(6 * 60 + 10); }
                else if (step == 2 && t >= 90) { step = 3; SetClock(23 * 60); }
                return;
            }
            if (step == 0 && t >= 15)
            {
                step = 1;
                int cell = DoomerfallOutdoorPacks.Cell;
                double wx = game.PlayerGPS.WorldX + 400, wz = game.PlayerGPS.WorldZ;
                DoomerfallOutdoorPacks.Pack pack = new DoomerfallOutdoorPacks.Pack
                {
                    cx = (long)Math.Floor(wx / cell), cz = (long)Math.Floor(wz / cell), wx = wx, wz = wz, town = mode == "town",
                };
                float placed = Time.unscaledTime;
                if (mode == "many")
                {
                    // 24 wild packs on three rings around the player (800, 1500, 2200 units), each with its own nearby cell
                    // for its id; with -dfarealevel 30 they are planned slaughter sized.
                    List<DoomerfallOutdoorPacks.Pack> many = new List<DoomerfallOutdoorPacks.Pack>();
                    for (int n = 0; n < 24; n++)
                    {
                        double a = (n % 8) * Math.PI / 4 + (n / 8) * 0.4, r = 800 + (n / 8) * 700;
                        many.Add(new DoomerfallOutdoorPacks.Pack { cx = pack.cx - 3 + n % 6, cz = pack.cz - 2 + n / 6, wx = wx - 400 + r * Math.Cos(a), wz = wz + r * Math.Sin(a) });
                    }
                    DoomerfallOutdoorPacks.TestSource = (into, night) =>
                    {
                        // The herds wander north at 50 units a second, so each spot is sent again about every 5 s.
                        double drift = (Time.unscaledTime - placed) * 50;
                        foreach (DoomerfallOutdoorPacks.Pack p in many)
                        {
                            DoomerfallOutdoorPacks.Pack now = p;
                            now.wz += drift;
                            into.Add(now);
                        }
                    };
                    Debug.Log("gridpacktest: 24 wild packs around the player");
                    return;
                }
                DoomerfallOutdoorPacks.TestSource = (List<DoomerfallOutdoorPacks.Pack> into, bool night) =>
                {
                    DoomerfallOutdoorPacks.Pack now = pack;
                    if (mode == "herd" && Time.unscaledTime - placed >= 25)
                        now.wz += 2000;
                    if (!now.town || night)
                        into.Add(now);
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

        // The nearest five cells whose real grid home is a town's (DoomerfallOutdoorPacks.Home 2), by rings of cells.
        static void LogTownHomes(int worldX, int worldZ)
        {
            int cell = DoomerfallOutdoorPacks.Cell, count = 0;
            long pcx = worldX / cell, pcz = worldZ / cell;
            for (long r = 0; r <= 200 && count < 5; r++)
                for (long cz = pcz - r; cz <= pcz + r && count < 5; cz++)
                    for (long cx = pcx - r; cx <= pcx + r && count < 5; cx++)
                        if (Math.Max(Math.Abs(cx - pcx), Math.Abs(cz - pcz)) == r && DoomerfallOutdoorPacks.Home(cx, cz) == 2)
                        {
                            DaggerfallConnect.Utility.DFPosition px = DaggerfallConnect.Arena2.MapsFile.WorldCoordToMapPixel((int)((cx + 0.5) * cell), (int)((cz + 0.5) * cell));
                            Debug.Log(string.Format("gridpacktest: town home cell {0},{1} at pixel {2},{3}, {4} cells away", cx, cz, px.X, px.Y, r));
                            count++;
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
