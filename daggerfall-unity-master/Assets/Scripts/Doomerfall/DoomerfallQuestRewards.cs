// Doomerfall: quest weapons become Doom guns (goal questrewards, owner 2026-12-04). Work notes 20261204-233432.
//
// A Daggerfall weapon or shield a quest makes (a reward item, a quest item that is a weapon, or a weapon Daggerfall's "magic_item"
// roll picked) is swapped for a Doom gun as the quest's Item resource is created, so the quest's text, its checks
// ("toting _weapon_") and its reward all name and use the gun. Rewards other than weapons stay Daggerfall's.
//
// The gun (decisions in the work notes, from the shop guns: Doom guns by WeaponValues.txt tier):
//   tier      from the weapon's Daggerfall material, two materials a tier: Iron, Steel common; Silver, Elven uncommon;
//             Dwarven, Mithril rare; Adamantium, Ebony very rare; Orcish, Daedric legendary. A tier the loaded set has no
//             guns in falls to the nearest lower tier with guns, then the nearest higher.
//   gun       within the tier, half the time a gun whose WeaponValues role uses this weapon kind as its Daggerfall template
//             (Longsword: rifle; Broadsword: shotgun; Katana: energy...), otherwise any gun in the tier.
//   pick      seeded by the quest's name, the item's symbol, the weapon kind and its material, so the same quest and
//             Daggerfall rolls always give the same gun.
//   material  the weapon's own; enchantments and a MAGIC.DEF or typed name go with it (DoomerfallGunCarry.TakeDaggerfallIdentity).
// Artifacts (weaponloot 01) become legendary guns that keep the artifact's name, enchantments and artifact flag
// (DoomerfallWeaponLoot.KeepIdentity); a quest's shield (Auriel's Shield, Spell Breaker) becomes a gun of its plate
// material the same way. Exceptions (kept as Daggerfall items): arrows, and any weapon when guns are off or the loaded
// set has none.
//
// The hook is null outside a bridge session, so plain Daggerfall Unity is unchanged.

using System;
using System.Collections.Generic;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestRewards : MonoBehaviour
    {
        /// <summary>Item.SetResource: the item to keep for (quest, symbol, Daggerfall's item, artifact line).</summary>
        public static Func<Quest, Symbol, DaggerfallUnityItem, bool, DaggerfallUnityItem> Swap;

        const long SeedKind = 11;   // LootSeed stream for quest guns (LootSeed uses 1-10 and 101)

        internal void Init() { Swap = SwapItem; }

        void OnDestroy() { if (Swap == (Func<Quest, Symbol, DaggerfallUnityItem, bool, DaggerfallUnityItem>)SwapItem) Swap = null; }

        internal static DaggerfallUnityItem SwapItem(Quest quest, Symbol symbol, DaggerfallUnityItem item, bool artifact)
        {
            string note;
            DoomerfallDoomItem gun = GunFor(quest != null ? quest.QuestName : "", symbol != null ? symbol.Name : "", item, artifact, out note);
            if (note != null && quest != null)
                QuestMachine.LogFormat(quest, "Doomerfall quest weapon {0}: {1}", symbol != null ? symbol.Original : "?", note);
            if (gun == null)
                return item;
            if (item.IsQuestItem)
                gun.LinkQuestItem(item.QuestUID, item.QuestItemSymbol);
            return gun;
        }

        /// <summary>The tier a Daggerfall weapon material maps to (index into DoomerfallShopLots.Tiers).</summary>
        internal static int TierFor(WeaponMaterialTypes material)
        {
            return Mathf.Clamp((int)material / 2, 0, DoomerfallShopLots.Tiers.Length - 1);
        }

        /// <summary>
        /// The Doom gun for a quest's Daggerfall weapon, or null to keep the item (not a weapon, or an exception; note says why).
        /// </summary>
        internal static DoomerfallDoomItem GunFor(string questName, string symbol, DaggerfallUnityItem weapon, bool artifact, out string note)
        {
            note = null;
            bool shield = weapon != null && weapon.ItemGroup == ItemGroups.Armor && weapon.IsShield;
            if (weapon == null || (weapon.ItemGroup != ItemGroups.Weapons && !shield) || weapon is DoomerfallDoomItem)
                return null;
            string kind = shield ? ((Armor)weapon.TemplateIndex).ToString() : ((Weapons)weapon.TemplateIndex).ToString();
            bool isArtifact = artifact || weapon.IsArtifact;
            if (!shield && weapon.TemplateIndex == (int)Weapons.Arrow)
            {
                note = "kept arrows (ammunition, not a weapon)";
                return null;
            }
            List<DoomerfallWeaponValues.Entry> guns = DoomerfallShopLots.GunsEnabled ? DoomerfallShopLots.Guns() : new List<DoomerfallWeaponValues.Entry>();
            if (guns.Count == 0)
            {
                note = "kept " + weapon.LongName + " (guns off, or the loaded set has none)";
                return null;
            }
            WeaponMaterialTypes material = DoomerfallWeaponLoot.MaterialOf(weapon);
            int want = isArtifact ? DoomerfallShopLots.Tiers.Length - 1 : TierFor(material); // weaponloot 01: an artifact is legendary
            int tier = -1;
            for (int step = 0; step < DoomerfallShopLots.Tiers.Length && tier < 0; step++)
                foreach (int t in new[] { want - step, want + step })
                    if (tier < 0 && t >= 0 && t < DoomerfallShopLots.Tiers.Length && guns.Exists(g => g.tier == DoomerfallShopLots.Tiers[t]))
                        tier = t;
            string tierName = DoomerfallShopLots.Tiers[tier];
            List<DoomerfallWeaponValues.Entry> inTier = guns.FindAll(g => g.tier == tierName);
            List<DoomerfallWeaponValues.Entry> sameKind = shield ? new List<DoomerfallWeaponValues.Entry>() : inTier.FindAll(g => (int)g.template == weapon.TemplateIndex);
            DoomerfallWeaponValues.Entry pick;
            bool kindPick;
            using (new LootSeed.Scope(LootSeed.Of(SeedKind, questName + "|" + symbol, weapon.TemplateIndex, (long)material)))
            {
                // The same kind is a lean, not a rule: half the time the whole tier is open, so no weapon type always gives one gun
                // (the Iron Dai-Katana always gave the BFG 9000, the tier's only superweapon).
                kindPick = sameKind.Count > 0 && UnityEngine.Random.value < 0.5f;
                List<DoomerfallWeaponValues.Entry> from = kindPick ? sameKind : inTier;
                pick = from[UnityEngine.Random.Range(0, from.Count)];
            }
            DoomerfallDoomItem gun = DoomerfallDoomItem.Create(pick.pickup, Dfb.DOOM_ITEM_GUN, 0, (int)material);
            DoomerfallWeaponLoot.KeepIdentity(gun, weapon);
            note = string.Format("{0} {1} ({2}) became {3} {4} tier {5}{6}{7} (role {8}{9})" + (isArtifact ? ", artifact" : ""), material, kind, weapon.LongName, pick.pickup, gun.LongName,
                tierName, tier != want ? " (wanted " + DoomerfallShopLots.Tiers[want] + ", none in set)" : "", weapon.HasLegacyEnchantments ? ", enchanted" : "",
                pick.role, kindPick ? ", same kind" : ", any gun in the tier");
            return gun;
        }
    }
}
