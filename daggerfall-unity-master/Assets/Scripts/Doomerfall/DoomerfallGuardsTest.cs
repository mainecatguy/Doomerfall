// Doomerfall: test only, with -dfguardtest. Once Doom and Daggerfall are both inside an open shop, tavern, or house,
// it calls PlayerEntity.SpawnCityGuards(true), the same call a detected theft makes, then logs Daggerfall's HP and
// its guard copies every two seconds, so a run shows whether Daggerfall's copies act on the player. With
// -dfguardtwice it calls them once more 8 s after the first call, and starts both calls over after each load
// (tools/luck/luck_guard.py). With -dfguardminute <m> it sets the clock to minute m of the current day just before
// each call and starts the calls over after each load, so separate runs and reloads call guards at the same game time
// (tools/guard_ids/guard_ids.py).

using DaggerfallWorkshop.Game.Entity;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallGuardsTest : MonoBehaviour
    {
        const float DelaySeconds = 3f, ReportSeconds = 2f;

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        float insideSince = -1, nextReport;
        bool spawned;
        int startHealth;

        const float AgainSeconds = 8f;
        bool twice, callAgain; // -dfguardtwice: 8 s after the first call, call the guards once more in the same building
        float againAt;
        int minute = -1; // -dfguardminute <m>

        void SetClock()
        {
            if (minute < 0)
                return;
            DaggerfallWorkshop.Utility.DaggerfallDateTime now = DaggerfallUnity.Instance.WorldTime.Now;
            now.FromSeconds((now.ToSeconds() / 86400UL) * 86400UL + (ulong)minute * 60UL + 5UL);
            bridge.LogLine("guardtest: clock set to " + now.LongDateTimeString());
        }

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            bridge = owner;
            sync = positionSync;
            twice = callAgain = System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-dfguardtwice") >= 0;
            string[] args = System.Environment.GetCommandLineArgs();
            int at = System.Array.IndexOf(args, "-dfguardminute");
            if (at >= 0 && at + 1 < args.Length)
                int.TryParse(args[at + 1], out minute);
            if (twice || minute >= 0)
                Serialization.SaveLoadManager.OnLoad += OnLoaded;
        }

        void OnDestroy()
        {
            Serialization.SaveLoadManager.OnLoad -= OnLoaded;
        }

        // With -dfguardtwice, every load starts the two calls over, so a reload can be compared with the first pass.
        void OnLoaded(Serialization.SaveData_v1 data)
        {
            spawned = false;
            insideSince = -1;
            callAgain = twice;
            bridge.LogLine("guardtest: a save loaded, the two guard calls start over");
        }

        void Update()
        {
            if (!GameManager.HasInstance || !sync.InGame)
                return;
            GameManager game = GameManager.Instance;
            if (!spawned)
            {
                DfbUzState peer;
                bridge.ReadPeerState(out peer);
                PlayerEnterExit enter = game.PlayerEnterExit;
                bool ready = peer.worldContext == Dfb.WORLD_INTERIOR && sync.ItemSpace(ref peer) &&
                    (enter.IsPlayerInsideOpenShop || enter.IsPlayerInsideTavern || enter.IsPlayerInsideResidence);
                if (!ready)
                {
                    insideSince = -1;
                    return;
                }
                if (insideSince < 0)
                    insideSince = Time.unscaledTime;
                if (Time.unscaledTime - insideSince < DelaySeconds)
                    return;
                spawned = true;
                startHealth = game.PlayerEntity.CurrentHealth;
                SetClock();
                game.PlayerEntity.SpawnCityGuards(true);
                bridge.LogLine(string.Format("guardtest: called SpawnCityGuards(true) inside, open shop {0}, health {1}", enter.IsPlayerInsideOpenShop, startHealth));
                nextReport = Time.unscaledTime + ReportSeconds;
                againAt = Time.unscaledTime + AgainSeconds;
                return;
            }
            if (callAgain && Time.unscaledTime >= againAt)
            {
                callAgain = false;
                SetClock();
                game.PlayerEntity.SpawnCityGuards(true);
                bridge.LogLine("guardtest: called SpawnCityGuards(true) again in the same building");
            }
            if (Time.unscaledTime < nextReport)
                return;
            nextReport = Time.unscaledTime + ReportSeconds;
            int guards = 0, active = 0, live = 0;
            float nearest = float.MaxValue;
            Vector3 player = game.PlayerObject.transform.position;
            // FindObjectsOfType skips inactive objects, and the copies can sit under an inactive parent.
            foreach (DaggerfallEntityBehaviour behaviour in Resources.FindObjectsOfTypeAll<DaggerfallEntityBehaviour>())
            {
                if (!behaviour.gameObject.scene.IsValid())
                    continue; // a prefab, not a scene object
                EnemyEntity enemy = behaviour.Entity as EnemyEntity;
                if (enemy == null || enemy.MobileEnemy.ID != (int)MobileTypes.Knight_CityWatch)
                    continue;
                guards++;
                if (behaviour.gameObject.activeInHierarchy)
                    live++;
                EnemyMotor motor = behaviour.GetComponent<EnemyMotor>();
                EnemyAttack attack = behaviour.GetComponent<EnemyAttack>();
                if ((motor && motor.enabled) || (attack && attack.enabled))
                    active++;
                nearest = Mathf.Min(nearest, Vector3.Distance(player, behaviour.transform.position));
            }
            bridge.LogLine(string.Format("guardtest: health {0} (start {1}), guard copies {2} ({7} active in the scene), with motor or attack enabled {3}, nearest {4:F1} m, DisableAI {5}, top window {6}",
                game.PlayerEntity.CurrentHealth, startHealth, guards, active, guards > 0 ? nearest : 0, game.DisableAI,
                DaggerfallUI.UIManager.TopWindow != null ? DaggerfallUI.UIManager.TopWindow.GetType().Name : "none", live));
        }
    }
}
