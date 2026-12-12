// Doomerfall test only (-dfcorpsedecaytest <days> <times>): each of the first <times> times Daggerfall follows the
// player out of a dungeon or out of a town's area, this passes <days> game days on Daggerfall's clock, one second later,
// so corpses left behind are older when the player returns (tools/corpse_decay/corpse_decay.py,
// tools/town_corpses/town_corpses.py).
//
// Logs one "corpsedecaytest:" line to the bridge log for each step.

using System;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallCorpseDecayTest : MonoBehaviour
    {
        float days;
        int times, done;
        float at = -1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int index = Array.IndexOf(args, "-dfcorpsedecaytest");
            float wantedDays;
            int wantedTimes;
            if (index < 0 || index + 2 >= args.Length || !float.TryParse(args[index + 1], out wantedDays) || !int.TryParse(args[index + 2], out wantedTimes))
                return;
            GameObject host = new GameObject("DoomerfallCorpseDecayTest");
            DontDestroyOnLoad(host);
            DoomerfallCorpseDecayTest test = host.AddComponent<DoomerfallCorpseDecayTest>();
            test.days = wantedDays;
            test.times = wantedTimes;
        }

        void Awake()
        {
            PlayerEnterExit.OnTransitionDungeonExterior += OnLeftDungeon;
            PlayerGPS.OnEnterLocationRect += OnEnteredTown;
            PlayerGPS.OnExitLocationRect += OnLeftTown;
        }

        void OnDestroy()
        {
            PlayerEnterExit.OnTransitionDungeonExterior -= OnLeftDungeon;
            PlayerGPS.OnEnterLocationRect -= OnEnteredTown;
            PlayerGPS.OnExitLocationRect -= OnLeftTown;
        }

        // A town counts only after 10 s inside it: the start's sync can step the player over a location's edge.
        float enteredTown = float.MaxValue;

        void OnLeftDungeon(PlayerEnterExit.TransitionEventArgs args) { Pass("left dungeon"); }
        void OnEnteredTown(DaggerfallConnect.DFLocation location) { enteredTown = Time.unscaledTime; }

        void OnLeftTown()   // tools/town_corpses/town_corpses.py run NAME decay
        {
            if (Time.unscaledTime - enteredTown > 10f)
                Pass("left town");
            enteredTown = float.MaxValue;
        }

        string why;

        void Pass(string reason)
        {
            if (done < times)
            {
                at = Time.unscaledTime + 1f;
                why = reason;
            }
        }

        void Update()
        {
            if (at < 0 || Time.unscaledTime < at)
                return;
            at = -1;
            done++;
            DaggerfallDateTime now = DaggerfallUnity.Instance.WorldTime.Now;
            string before = now.LongDateTimeString();
            uint minutesBefore = now.ToClassicDaggerfallTime();
            now.RaiseTime(days * DaggerfallDateTime.SecondsPerDay);
            string line = string.Format("corpsedecaytest: {6} ({0} of {1}), clock {2} -> {3} (game minute {4} -> {5})",
                done, times, before, now.LongDateTimeString(), minutesBefore, now.ToClassicDaggerfallTime(), why);
            Debug.Log(line);
            DoomerfallBridge bridge = FindObjectOfType<DoomerfallBridge>();
            if (bridge)
                bridge.LogLine(line);
        }
    }
}
