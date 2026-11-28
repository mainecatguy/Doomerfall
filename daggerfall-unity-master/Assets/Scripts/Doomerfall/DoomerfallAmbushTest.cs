// Doomerfall test only (-dfambushtest): makes Daggerfall's dungeon rest ambush roll certain while its enemy alert is up,
// so a paired test does not wait on a 1-in-36 chance. Everything else is Daggerfall's own path: the alert gate, the
// 12-minute spawn window in PlayerEntity.IntermittentEnemySpawn, and DoomerfallEncounters. Uses Daggerfall Unity's
// formula override for RollRandomSpawn_Dungeon. Starts itself from the flag; no game class calls it.

using System;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Utility.ModSupport;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallAmbushTest
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfambushtest") < 0)
                return;
            FormulaHelper.RegisterOverride<Func<int>>(new Mod(), "RollRandomSpawn_Dungeon",
                () => GameManager.Instance.PlayerEntity.EnemyAlertActive ? 0 : 1);
            Debug.Log("DoomerfallAmbushTest: dungeon rest ambush roll is certain while the enemy alert is up");
        }
    }
}
