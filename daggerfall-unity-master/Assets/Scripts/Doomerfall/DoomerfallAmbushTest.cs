// Doomerfall test only (-dfambushtest): makes Daggerfall's dungeon rest ambush roll certain while its enemy alert is up,
// so a paired test does not wait on a 1-in-36 chance. Everything else is Daggerfall's own path: the alert gate, the
// 12-minute spawn window in PlayerEntity.IntermittentEnemySpawn, and DoomerfallEncounters. Uses Daggerfall Unity's
// formula override for RollRandomSpawn_Dungeon. When Daggerfall's rest window opens while the alert is up, it chooses
// Rest Until Healed (the window's own button handler), as a player would. Starts itself from the flag; no game class
// calls it.

using System;
using System.Reflection;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Game.Utility.ModSupport;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallAmbushTest : MonoBehaviour
    {
        object chosenFor;
        string lastGates;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfambushtest") < 0)
                return;
            FormulaHelper.RegisterOverride<Func<int>>(new Mod(), "RollRandomSpawn_Dungeon",
                () => GameManager.Instance.PlayerEntity.EnemyAlertActive ? 0 : 1);
            GameObject host = new GameObject("DoomerfallAmbushTest");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallAmbushTest>();
            Debug.Log("DoomerfallAmbushTest: dungeon rest ambush roll is certain while the enemy alert is up");
        }

        void Update()
        {
            if (!DaggerfallUI.Instance || !GameManager.HasInstance || GameManager.Instance.PlayerEntity == null)
                return;
            var player = GameManager.Instance.PlayerEntity;
            string gates = string.Format("DoomerfallAmbushTest: alert {0} prevent {1} resting {2} swimming {3} inside {4} relays {5}", player.EnemyAlertActive,
                player.PreventEnemySpawns, player.IsResting, GameManager.Instance.PlayerEnterExit.IsPlayerSwimming,
                GameManager.Instance.PlayerEnterExit.IsPlayerInsideDungeon, DoomerfallEncounters.Rolled != null);
            if (gates != lastGates)
                Debug.Log(lastGates = gates);
            DaggerfallRestWindow rest = DaggerfallUI.UIManager.TopWindow as DaggerfallRestWindow;
            if (rest == null || rest == chosenFor || !GameManager.Instance.PlayerEntity.EnemyAlertActive)
                return;
            chosenFor = rest;
            MethodInfo healed = typeof(DaggerfallRestWindow).GetMethod("HealedButton_OnMouseClick", BindingFlags.Instance | BindingFlags.NonPublic);
            healed.Invoke(rest, new object[] { null, Vector2.zero });
            Debug.Log("DoomerfallAmbushTest: chose Rest Until Healed");
        }
    }
}
