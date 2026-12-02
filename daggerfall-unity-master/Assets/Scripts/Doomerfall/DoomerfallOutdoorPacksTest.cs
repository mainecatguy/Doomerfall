// Doomerfall test only (-dfoutdoorpacktest [wild]): makes Daggerfall's next outdoor random encounter roll certain (town
// at night, wilderness by day or night) through Daggerfall Unity's formula overrides, and once the player has been
// outdoors for a while (with "wild": outside every location rectangle) moves the clock to two minutes before the next
// night spawn window, so a paired test does not wait hours of game time on a 1-in-24 chance. Everything after that is
// the real path: DoomerfallOutdoorPacks' minute loop, IntermittentEnemySpawn's gates, the seeded enemy pick, the monster
// ledger and Doom's pack. One encounter per run. Starts itself from the flag; no game class calls it.

using System;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Utility.ModSupport;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallOutdoorPacksTest : MonoBehaviour
    {
        static bool fired;
        bool wild, timeSet;
        float outsideSince = -1, nextLog;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfoutdoorpacktest");
            if (at < 0)
                return;
            Func<int> once = () => { if (fired) return 1; fired = true; return 0; };
            Mod mod = new Mod();
            FormulaHelper.RegisterOverride(mod, "RollRandomSpawn_LocationNight", once);
            FormulaHelper.RegisterOverride(mod, "RollRandomSpawn_WildernessDay", once);
            FormulaHelper.RegisterOverride(mod, "RollRandomSpawn_WildernessNight", once);
            GameObject go = new GameObject("DoomerfallOutdoorPacksTest");
            DontDestroyOnLoad(go);
            go.AddComponent<DoomerfallOutdoorPacksTest>().wild = at + 1 < args.Length && args[at + 1] == "wild";
            Debug.Log("DoomerfallOutdoorPacksTest: the next outdoor encounter roll is certain" + (args.Length > at + 1 && args[at + 1] == "wild" ? " (wilderness)" : ""));
        }

        void Update()
        {
            if (!GameManager.HasInstance || GameManager.Instance.PlayerEntity == null || !GameManager.Instance.PlayerGPS || !GameManager.Instance.PlayerEnterExit)
                return;
            GameManager game = GameManager.Instance;
            uint now = DaggerfallUnity.Instance.WorldTime.DaggerfallDateTime.ToClassicDaggerfallTime();
            if (Time.unscaledTime > nextLog)
            {
                nextLog = Time.unscaledTime + 5;
                Debug.Log(string.Format("outdoorpacktest: minute {0} inside {1} in town rect {2} pixel {3},{4} fired {5}", now,
                    game.PlayerEnterExit.IsPlayerInside, game.PlayerGPS.IsPlayerInLocationRect, game.PlayerGPS.CurrentMapPixel.X, game.PlayerGPS.CurrentMapPixel.Y, fired));
            }
            bool ready = !game.PlayerEnterExit.IsPlayerInside && (!wild || !game.PlayerGPS.IsPlayerInLocationRect);
            if (!ready)
            {
                outsideSince = -1;
                return;
            }
            if (outsideSince < 0)
                outsideSince = Time.unscaledTime;
            if (timeSet || Time.unscaledTime - outsideSince < 15)
                return;
            timeSet = true;
            uint target = now + 3;
            while ((target / 12) % 12 != 0 || (target % 1440 >= 360 && target % 1440 <= 1080))
                target++;
            DaggerfallUnity.Instance.WorldTime.Now.RaiseTime((target - 2 - now) * 60);
            Debug.Log("outdoorpacktest: clock moved from minute " + now + " to " + (target - 2) + ", spawn window at " + target);
        }
    }
}
