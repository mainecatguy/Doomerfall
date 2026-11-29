// Doomerfall: punches and kicks spend Daggerfall fatigue instead of DRLA's stamina (owner, 2026-11-28). Input:
// DFB_KIND_FIST_STAMINA, the DRLA stamina Doom's fist moves spent (mods/doomerfall/drla-src/zscript.txt). Each point
// costs 1/25 of a displayed fatigue point, so 64/25 of Daggerfall's internal units; the part below one unit is carried
// to the next move. Exhaustion at zero is Daggerfall's own rule (PlayerEntity_OnExhausted).

using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Serialization;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallFistFatigue
    {
        const int StaminaPerPoint = 25;
        static int remainder; // in 1/25ths of an internal fatigue unit
        internal static uint Total { get; private set; } // stamina charged this session (DoomerfallFistFatigueTest)

        internal static void OnSpent(DoomerfallBridge bridge, uint stamina)
        {
            PlayerEntity player = GameManager.HasInstance ? GameManager.Instance.PlayerEntity : null;
            // A move still in flight when a load starts belongs to the character being replaced.
            if (player == null || (SaveLoadManager.Instance != null && SaveLoadManager.Instance.LoadInProgress))
                return;
            int owed = remainder + (int)System.Math.Min(stamina, 1000u) * DaggerfallEntity.FatigueMultiplier;
            int units = owed / StaminaPerPoint;
            remainder = owed % StaminaPerPoint;
            int before = player.CurrentFatigue;
            player.DecreaseFatigue(units);
            Total += stamina;
            if (bridge.LogEnabled)
                bridge.LogLine(string.Format("fistfatigue: {0} stamina, {1} units, fatigue {2} -> {3}, remainder {4}/25",
                    stamina, units, before, player.CurrentFatigue, remainder));
        }
    }
}
