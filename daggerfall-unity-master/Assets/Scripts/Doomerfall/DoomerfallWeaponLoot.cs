// Doomerfall: no Daggerfall weapon or shield reaches the player (goal weaponloot 01, owner 2026-12-09: "all daggerfall
// weapons and shields need to be completely removed and replaced with playable doom weapons at their rarities").
// Work notes: work/notes/20261212-105532.md (every creation path and its hook).
//
// Each place Daggerfall makes loot, stock or a reward passes what it made through here, so a Daggerfall weapon or shield
// becomes a Doom gun of the loaded set:
//   tier      rolled with ShopLots.txt's convert_tier_weights (the shop guns' effective tier odds), only among tiers the
//             set has guns in and, in a shop, whose rarity the shop's quality allows (as DoomerfallShopLots.PickGun).
//             An artifact is legendary (or the nearest tier the set has).
//   gun       picked evenly within the tier, as the shop guns are.
//   material  the weapon's own; a shield's plate material, leather and chain as Iron.
//   kept      enchantments, MAGIC.DEF or artifact name (DoomerfallGunCarry.TakeDaggerfallIdentity), artifact flag,
//             identified or not, wear (condition share, and the value cut that wear gave), the enchantments' share of
//             the value, quest item link, and a conjured item's lifetime.
//   arrows    become the same number of Regular bullets (Doom has no arrows).
// Quest items are made by DoomerfallQuestRewards (its own owner-approved pick); this class only handles the rest.
//
// The roll is seeded from Unity's generator state (read, not advanced) or from a caller's seed, so a seeded loot roll
// converts the same way in every game, and the draws never shift the caller's later rolls. Outside a bridge session, or
// with guns off or no guns in the loaded set, nothing changes.

using System;
using System.Collections.Generic;
using System.Globalization;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallWeaponLoot
    {
        const long SeedKind = 0x57504E4C; // "WPNL": this class's own LootSeed stream
        internal const int AnyShop = 20;  // highest rarity: no shop quality cap

        /// <summary>Sees each conversion (null in play): Daggerfall's item, the Doom item made from it.</summary>
        internal static Action<DaggerfallUnityItem, DaggerfallUnityItem> Observer;

        /// <summary>The loot test (DoomerfallWeaponLootTest) runs without Doom; it stands in for a bridge session.</summary>
        internal static bool TestSession;

        internal static bool Active
        {
            get { return (DoomerfallBridge.SessionActive || TestSession) &&DoomerfallShopLots.GunsEnabled && DoomerfallShopLots.Guns().Count > 0; }
        }

        /// <summary>A Daggerfall weapon (arrows included) or shield.</summary>
        internal static bool IsDaggerfallWeapon(DaggerfallUnityItem item)
        {
            return item != null && !(item is DoomerfallDoomItem) && !(item is DoomerfallAmmoItem)
                && (item.ItemGroup == ItemGroups.Weapons || (item.ItemGroup == ItemGroups.Armor && item.IsShield));
        }

        /// <summary>Replaces every Daggerfall weapon and shield in the collection. Equipped items are left alone.</summary>
        internal static void ConvertAll(ItemCollection items, int maxRarity = AnyShop, int seed = 0)
        {
            if (items == null || !Active)
                return;
            List<DaggerfallUnityItem> found = new List<DaggerfallUnityItem>();
            for (int i = 0; i < items.Count; i++)
                if (IsDaggerfallWeapon(items.GetItem(i)) && !items.GetItem(i).IsEquipped)
                    found.Add(items.GetItem(i));
            for (int i = 0; i < found.Count; i++)
            {
                items.RemoveItem(found[i]);
                items.AddItem(Convert(found[i], maxRarity, seed, i), ItemCollection.AddPosition.Back, true);
            }
        }

        internal static void ConvertAll(List<DaggerfallUnityItem> items, int maxRarity = AnyShop, int seed = 0)
        {
            if (items == null || !Active)
                return;
            for (int i = 0; i < items.Count; i++)
                items[i] = Convert(items[i], maxRarity, seed, i);
        }

        internal static void ConvertAll(DaggerfallUnityItem[] items, int maxRarity = AnyShop, int seed = 0)
        {
            if (items == null || !Active)
                return;
            for (int i = 0; i < items.Length; i++)
                items[i] = Convert(items[i], maxRarity, seed, i);
        }

        /// <summary>The Doom item for a Daggerfall weapon or shield; anything else is returned as it is.</summary>
        internal static DaggerfallUnityItem Convert(DaggerfallUnityItem item, int maxRarity = AnyShop, int seed = 0, int salt = 0)
        {
            if (!Active || !IsDaggerfallWeapon(item))
                return item;
            DaggerfallUnityItem made;
            if (item.IsOfTemplate(ItemGroups.Weapons, (int)Weapons.Arrow))
                made = new DoomerfallAmmoItem(0, DoomerfallAmmoTiers.Regular, Mathf.Max(1, item.stackCount)); // bullets
            else
            {
                string state = seed != 0 ? null : JsonUtility.ToJson(UnityEngine.Random.state);
                using (new LootSeed.Scope(LootSeed.Of(SeedKind, state, seed, salt, item.TemplateIndex, item.nativeMaterialValue, item.LegacyEnchantments != null ? item.LegacyEnchantments.Length : 0)))
                    made = MakeGun(item, maxRarity);
            }
            made.TimeForItemToDisappear = item.TimeForItemToDisappear;
            if (Observer != null)
                Observer(item, made);
            return made;
        }

        static DoomerfallDoomItem MakeGun(DaggerfallUnityItem item, int maxRarity)
        {
            WeaponMaterialTypes material = MaterialOf(item);
            List<DoomerfallWeaponValues.Entry> guns = DoomerfallShopLots.Guns();
            int tier = item.IsArtifact ? NearestTier(guns, DoomerfallShopLots.Tiers.Length - 1) : RollTier(guns, maxRarity);
            string tierName = DoomerfallShopLots.Tiers[tier];
            List<DoomerfallWeaponValues.Entry> inTier = guns.FindAll(g => g.tier == tierName);
            DoomerfallWeaponValues.Entry pick = inTier[UnityEngine.Random.Range(0, inTier.Count)];
            DoomerfallDoomItem gun = DoomerfallDoomItem.Create(pick.pickup, Dfb.DOOM_ITEM_GUN, 0, (int)material);
            KeepIdentity(gun, item);
            return gun;
        }

        /// <summary>What made the Daggerfall item unique, put on the gun made from it (also DoomerfallQuestRewards).</summary>
        internal static void KeepIdentity(DoomerfallDoomItem gun, DaggerfallUnityItem item)
        {
            WeaponMaterialTypes material = gun.Material;
            bool magic = item.HasLegacyEnchantments || item.IsArtifact;
            DoomerfallGunCarry.TakeDaggerfallIdentity(gun, item);
            if (item.IsArtifact)
                gun.flags |= (ushort)(item.flags & 0x800); // artifactMask: still the artifact
            if (!item.IsIdentified)
                gun.flags &= unchecked((ushort)~0x20);     // identifiedMask: a magic weapon found unidentified stays so
            if (magic)                                     // the enchantments' share of Daggerfall's price comes along
                gun.value += Mathf.Max(0, item.value - PlainValue(item, material));
            if (item.maxCondition > 0 && item.currentCondition < item.maxCondition)
            {
                // Worn: the gun keeps the weapon's share of condition, and its price falls the same way (shop lots' Worn).
                float share = (float)item.currentCondition / item.maxCondition;
                gun.currentCondition = Mathf.Max(1, Mathf.RoundToInt(gun.maxCondition * share));
                if (!magic)
                    gun.value = Mathf.Max(1, Mathf.RoundToInt(gun.value * share));
            }
            if (item.IsQuestItem)
                gun.LinkQuestItem(item.QuestUID, item.QuestItemSymbol);
        }

        internal static WeaponMaterialTypes MaterialOf(DaggerfallUnityItem item)
        {
            int m = item.nativeMaterialValue;
            if (item.ItemGroup == ItemGroups.Armor)
                m = m >= (int)ArmorMaterialTypes.Iron ? m - (int)ArmorMaterialTypes.Iron : 0; // leather and chain count as Iron
            return (WeaponMaterialTypes)Mathf.Clamp(m, 0, (int)WeaponMaterialTypes.Daedric);
        }

        // Daggerfall's price for the same item with no enchantments.
        static int PlainValue(DaggerfallUnityItem item, WeaponMaterialTypes material)
        {
            if (item.ItemGroup == ItemGroups.Weapons)
                return ItemBuilder.CreateWeapon((Weapons)item.TemplateIndex, material).value;
            return ItemBuilder.CreateArmor(Genders.Male, Races.Breton, (Armor)item.TemplateIndex, (ArmorMaterialTypes)item.nativeMaterialValue).value;
        }

        /// <summary>The tier weights used for conversion, common first (ShopLots.txt convert_tier_weights).</summary>
        internal static float[] TierWeights()
        {
            string[] w = DoomerfallShopLots.SettingText("convert_tier_weights", "60,30,10,5,4").Split(',');
            float[] weights = new float[DoomerfallShopLots.Tiers.Length];
            for (int k = 0; k < weights.Length && k < w.Length; k++)
                float.TryParse(w[k], NumberStyles.Float, CultureInfo.InvariantCulture, out weights[k]);
            return weights;
        }

        /// <summary>A tier rolled by TierWeights among tiers with guns and a rarity the shop allows.</summary>
        internal static int RollTier(List<DoomerfallWeaponValues.Entry> guns, int maxRarity)
        {
            float[] weight = TierWeights();
            float total = 0;
            for (int k = 0; k < weight.Length; k++)
            {
                string name = DoomerfallShopLots.Tiers[k];
                if (!guns.Exists(g => g.tier == name) || DoomerfallShopLots.RarityOf(name) > maxRarity)
                    weight[k] = 0;
                total += weight[k];
            }
            if (total <= 0)
                return NearestTier(guns, 0);
            float roll = UnityEngine.Random.value * total;
            for (int k = 0; k < weight.Length; k++)
            {
                roll -= weight[k];
                if (roll < 0 && weight[k] > 0)
                    return k;
            }
            int last = weight.Length - 1;
            while (weight[last] <= 0)
                last--;
            return last;
        }

        static int NearestTier(List<DoomerfallWeaponValues.Entry> guns, int want)
        {
            for (int step = 0; step < DoomerfallShopLots.Tiers.Length; step++)
                foreach (int t in new[] { want - step, want + step })
                    if (t >= 0 && t < DoomerfallShopLots.Tiers.Length && guns.Exists(g => g.tier == DoomerfallShopLots.Tiers[t]))
                        return t;
            return 0;
        }

        /// <summary>A new bridged character (DoomerfallStartingGun.Give): Daggerfall's starting weapons and shield, taken off
        /// and converted at the common tier, as Iron and Steel starting gear is plain.</summary>
        internal static void ConvertStartingGear(PlayerEntity player)
        {
            if (player == null || !Active)
                return;
            for (int i = 0; i < player.Items.Count; i++)
            {
                DaggerfallUnityItem item = player.Items.GetItem(i);
                if (IsDaggerfallWeapon(item) && item.IsEquipped && player.ItemEquipTable.UnequipItem(item) && item.ItemGroup == ItemGroups.Armor)
                    player.UpdateEquippedArmorValues(item, false);
            }
            ConvertAll(player.Items, DoomerfallShopLots.RarityOf("common"));
        }
    }
}
