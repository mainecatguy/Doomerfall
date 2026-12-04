// Doomerfall: the Hauling skill (slot 11, governed by Strength): how much the player can carry, the weight perks, and
// its training from running. Owner, 2026-12-02 (player rules in manual.md, Hauling). Daggerfall owns weights and
// encumbrance, so this is all Daggerfall-side; Doom needs nothing new.
//
// Maximum carry (kg) = Strength x 1.5 (FormulaHelper.MaxEncumbrance, so mods that override it still apply)
//   x (1 + increased)           increased: Willpower -20% at 0 to +20% at 100, plus any effect's weight allowance
//   x 1.3                       every character
//   x (1 + Hauling / 100)       +0% to +100% from the skill
//   x 1.3                       at Hauling 100 (perk)
// Perks: 25 ammo weighs 25% less; 50 ammo weighs 50% less (in total); 75 gold weighs nothing; 100 the x1.3 above.
// "Ammo" is Doom's reserve ammo stacks (DoomerfallAmmoItem) and arrows. Values use the live skill and attributes, as
// Daggerfall's own skill effects (Running speed, Lockpicking) do.
// Training: Hauling uses = Running uses from running in Doom x 2 x (carried / maximum), the load counting as full when
// over the maximum. DoomerfallRunning passes its uses here.

using System;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Banking;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Items;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public static class DoomerfallHauling
    {
        public const DFCareer.Skills Skill = DFCareer.Skills.Hauling;
        public const double BaselineMore = 1.3;     // every character carries 30% more
        public const double WillpowerSpan = 0.2;    // -20% at Willpower 0 to +20% at 100 (increased)
        public const double PerkMore = 1.3;         // Hauling 100: another 30% more
        public const int AmmoPerk1 = 25, AmmoPerk2 = 50, GoldPerk = 75, CarryPerk = 100;
        public const double TrainingRate = 2.0;     // a full load trains at twice Running's rate

        static double pendingUses;                  // the fraction of a Hauling use carried between reports

        /// <summary>The maximum carry weight in kg for these values (the formula above).</summary>
        public static int MaxEncumbrance(int strength, int willpower, int hauling, float otherIncreased = 0)
        {
            double increased = 1 + WillpowerIncreased(willpower) + otherIncreased;
            int skill = Math.Max(0, Math.Min(100, hauling));
            double more = BaselineMore * (1 + skill / 100.0) * (skill >= CarryPerk ? PerkMore : 1);
            return (int)Math.Floor(FormulaHelper.MaxEncumbrance(strength) * Math.Max(0, increased) * more + 1e-6);
        }

        /// <summary>The player's maximum carry weight. otherIncreased: the entity's effect weight allowance.</summary>
        public static int MaxEncumbrance(PlayerEntity player, float otherIncreased)
        {
            return MaxEncumbrance(player.Stats.LiveStrength, player.Stats.LiveWillpower, HaulingOf(player), otherIncreased);
        }

        /// <summary>Willpower's part of the increased pool: -0.2 at 0, 0 at 50, +0.2 at 100.</summary>
        public static double WillpowerIncreased(int willpower)
        {
            return (Math.Max(0, Math.Min(100, willpower)) - 50) / 50.0 * WillpowerSpan;
        }

        public static int HaulingOf(PlayerEntity player)
        {
            return player != null && player.Skills != null ? player.Skills.GetLiveSkillValue(Skill) : 0;
        }

        /// <summary>The share of an ammo round's weight the player carries at this Hauling value.</summary>
        public static float AmmoWeightFactor(int hauling)
        {
            return hauling >= AmmoPerk2 ? 0.5f : hauling >= AmmoPerk1 ? 0.75f : 1f;
        }

        public static bool IsAmmo(DaggerfallUnityItem item)
        {
            return item is DoomerfallAmmoItem || item.IsOfTemplate(ItemGroups.Weapons, (int)Weapons.Arrow);
        }

        /// <summary>One unit of this item's weight when the player carries it (after the ammo perks).</summary>
        public static float CarriedUnitWeight(PlayerEntity player, DaggerfallUnityItem item)
        {
            if (item.IsOfTemplate(ItemGroups.Currency, (int)Currency.Gold_pieces))
                return GoldPieceWeight(player); // a gold pile becomes GoldPieces when taken
            float weight = item.EffectiveUnitWeightInKg();
            return IsAmmo(item) ? weight * AmmoWeightFactor(HaulingOf(player)) : weight;
        }

        /// <summary>The weight of the items the player carries (after the ammo perks).</summary>
        public static float ItemsWeight(PlayerEntity player, ItemCollection items)
        {
            float factor = AmmoWeightFactor(HaulingOf(player));
            float weight = 0;
            for (int i = 0; i < items.Count; i++)
            {
                DaggerfallUnityItem item = items.GetItem(i);
                float unit = item.EffectiveUnitWeightInKg();
                weight += item.stackCount * (IsAmmo(item) ? unit * factor : unit);
            }
            return weight;
        }

        /// <summary>One gold piece's weight when the player carries it: nothing from Hauling 75.</summary>
        public static float GoldPieceWeight(PlayerEntity player)
        {
            return HaulingOf(player) >= GoldPerk ? 0f : DaggerfallBankManager.goldPieceWeightInKg;
        }

        /// <summary>The load share that trains Hauling: carried / maximum, from 0 to 1.</summary>
        public static double LoadShare(PlayerEntity player)
        {
            int max = player.MaxEncumbrance;
            return max <= 0 ? 1 : Math.Max(0, Math.Min(1, player.CarriedWeight / max));
        }

        /// <summary>Tallies Hauling for running: runningUses (with fraction) are the Running uses the same running
        /// earned. Returns the whole Hauling uses tallied.</summary>
        internal static short TallyFromRunning(PlayerEntity player, double runningUses)
        {
            pendingUses += runningUses * TrainingRate * LoadShare(player);
            short uses = (short)Math.Floor(pendingUses);
            pendingUses -= uses;
            if (uses > 0)
                player.TallySkill(Skill, uses);
            return uses;
        }
    }
}
