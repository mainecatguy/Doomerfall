// Doomerfall: "all sources of HP restoration are 3x" Daggerfall's (gamedesign/hp.md, owner 2026-11-26). Each of
// Daggerfall's partial heals of the player passes its amount through here; resting is scaled in
// FormulaHelper.CalculateHealthRecoveryRate by the same factor. Full heals already restore all of max HP, which does
// not change.

using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public static class DoomerfallHealing
    {
        /// <summary>The HP to restore where Daggerfall would restore amount: 3x for the player in a bridge session,
        /// unchanged otherwise.</summary>
        public static int Amount(DaggerfallEntity healed, int amount)
        {
            return healed is PlayerEntity ? amount * FormulaHelper.DoomerfallHealthRecoveryScale : amount;
        }
    }
}
