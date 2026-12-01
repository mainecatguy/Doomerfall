// Doomerfall: test only, with -dfoutdoorguards <mode> (tools/outdoor_guards/outdoor_guards.py). Once Doom and
// Daggerfall are both outdoors for a few seconds it commits Daggerfall's crime for the mode:
//   pickpocket  a failed pickpocket, as PlayerActivate does it (Pickpocketing, then SpawnCityGuards(true))
//   spawner     the FoeSpawner PlayerEntity.SpawnCityGuards makes when no townsperson is near (2-5 city watch)
//   hours       as pickpocket, then raises Daggerfall's clock three hours in six-minute steps
//   assault     what DoomerfallTownspeople.ApplyCrime does when Doom shoots a watchman (Assault, SpawnCityGuard on his spot)
//   watchman    nothing (Doom shoots a watchman)
// Every two seconds it logs the city watch on Daggerfall's side and what Daggerfall's rest check says.

using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Utility;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallOutdoorGuardsTest : MonoBehaviour
    {
        const float DelaySeconds = 8f, ReportSeconds = 2f, StepSeconds = 0.25f;
        const int HourSteps = 30, StepGameSeconds = 6 * 60;

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        string mode;
        float outsideSince = -1, nextReport, nextStep;
        bool done;
        int steps, peak;

        internal static void Attach(DoomerfallBridge owner, DoomerfallPositionSync positionSync, string[] args)
        {
            int at = System.Array.IndexOf(args, "-dfoutdoorguards");
            if (at < 0 || at + 1 >= args.Length)
                return;
            DoomerfallOutdoorGuardsTest test = owner.gameObject.AddComponent<DoomerfallOutdoorGuardsTest>();
            test.bridge = owner;
            test.sync = positionSync;
            test.mode = args[at + 1];
            owner.LogLine("ogtest: mode " + test.mode);
        }

        void Update()
        {
            if (!GameManager.HasInstance || !sync.InGame)
                return;
            GameManager game = GameManager.Instance;
            if (!done)
            {
                DfbUzState peer;
                bridge.ReadPeerState(out peer);
                if (peer.worldContext != Dfb.WORLD_EXTERIOR || game.PlayerEnterExit.IsPlayerInside)
                {
                    outsideSince = -1;
                    return;
                }
                if (outsideSince < 0)
                    outsideSince = Time.unscaledTime;
                if (Time.unscaledTime - outsideSince < DelaySeconds)
                    return;
                done = true;
                nextReport = 0;
                Commit(game);
            }
            if (mode == "hours" && steps < HourSteps && Time.unscaledTime >= nextStep)
            {
                nextStep = Time.unscaledTime + StepSeconds;
                steps++;
                DaggerfallUnity.Instance.WorldTime.Now.RaiseTime(StepGameSeconds);
                if (steps == HourSteps)
                    bridge.LogLine("ogtest: raised the clock 3 hours, now " + DaggerfallUnity.Instance.WorldTime.Now.LongDateTimeString());
            }
            if (Time.unscaledTime >= nextReport)
            {
                nextReport = Time.unscaledTime + ReportSeconds;
                Report(game);
            }
        }

        void Commit(GameManager game)
        {
            PlayerEntity player = game.PlayerEntity;
            if (mode == "pickpocket" || mode == "hours")
            {
                player.CrimeCommitted = PlayerEntity.Crimes.Pickpocketing;
                player.SpawnCityGuards(true);
                bridge.LogLine("ogtest: failed pickpocket, SpawnCityGuards(true), crime " + player.CrimeCommitted + ", time " + DaggerfallUnity.Instance.WorldTime.Now.LongDateTimeString());
            }
            else if (mode == "assault")
            {
                // DoomerfallTownspeople.ApplyCrime for a shot watchman: assault, and the city watch on his spot (here 4 m ahead).
                player.CrimeCommitted = PlayerEntity.Crimes.Assault;
                Transform me = game.PlayerObject.transform;
                player.SpawnCityGuard(me.position + me.forward * 4, Vector3.forward);
                bridge.LogLine("ogtest: assault on a watchman, city watch spawned on his spot");
            }
            else if (mode == "spawner")
            {
                player.CrimeCommitted = PlayerEntity.Crimes.Pickpocketing;
                GameObjectHelper.CreateFoeSpawner(true, MobileTypes.Knight_CityWatch, Random.Range(2, 5 + 1), 12.8f, 51.2f);
                bridge.LogLine("ogtest: made the city watch FoeSpawner of PlayerEntity.SpawnCityGuards");
            }
        }

        void Report(GameManager game)
        {
            int all = 0, active = 0;
            foreach (DaggerfallEntityBehaviour behaviour in Resources.FindObjectsOfTypeAll<DaggerfallEntityBehaviour>())
            {
                if (!behaviour.gameObject.scene.IsValid())
                    continue;
                EnemyEntity enemy = behaviour.Entity as EnemyEntity;
                if (enemy == null || enemy.MobileEnemy.ID != (int)MobileTypes.Knight_CityWatch)
                    continue;
                all++;
                if (behaviour.gameObject.activeInHierarchy)
                    active++;
            }
            peak = Mathf.Max(peak, all);
            bridge.LogLine(string.Format("ogtest: city watch copies {0} ({1} active, peak {2}), hostile count {3}, spawners {4}, crime {5}, inside {6}, time {7}",
                all, active, peak, game.HowManyEnemiesOfType(MobileTypes.Knight_CityWatch, false, true), System.Linq.Enumerable.Count(ActiveGameObjectDatabase.GetActiveFoeSpawners()),
                game.PlayerEntity.CrimeCommitted, game.PlayerEnterExit.IsPlayerInside, DaggerfallUnity.Instance.WorldTime.Now.LongDateTimeString()));
        }
    }
}
