// Doomerfall: what a gun dropped on Doom's floor carries back to Daggerfall (goal enchantedguns, notes plan A).
//
// Daggerfall's record of a gun leaves its inventory when the gun is dropped on Doom's floor, and taking the pickup again
// makes a new record. So that the taken gun is the same gun, its Daggerfall facts ride on the pickup as Doom inventory
// tokens (mods/doomerfall/src/zscript/DoomerfallGuns.zs, DoomerfallGunCarry and its subclasses), the way its material
// does (DoomerfallGunMaterial): each enchantment, its condition, its Daggerfall name, its ammo tier and its enchantment
// pools. Only a gun the player dropped carries them; a floor gun never held has none and is made new. Doom only keeps them: the area
// record keeps a floor item's tokens (dd_treadmill.cpp CarriedText), the take sends them back (dd_items.cpp), and the
// look label shows the name (dd_look.cpp). Daggerfall's custom (mod) enchantments are not carried; the item maker's are
// classic ones.

using System;
using System.Collections.Generic;
using System.Text;
using DaggerfallConnect.FallExe;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallGunCarry
    {
        // Token classes. Amounts are always above 0, because Doom drops a token with none.
        internal const string EnchantPrefix = "DoomerfallGunEnchant";   // 0..9: (type + 1) << 16 | (ushort)param
        internal const string ConditionClass = "DoomerfallGunCondition"; // current | max << 16 (a gun's max is at most 6400)
        internal const string NamePrefix = "DoomerfallGunName";         // 0..15: three UTF-8 bytes of the name, first in the low byte
        internal const string AmmoTierClass = "DoomerfallGunAmmoTier";  // the gun's ammo tier, as typeDependentData keeps it
        // 0..7: enchantment k's live pool, Doom's DoomerfallGunMagicPool<k> line. Doom's Drop puts these on the pickup from the
        // gun's state (the live pools of the gun in Doom's hands, or the stored ones of a gun in the inventory), and the
        // take turns them back into the gun's state lines, so dropping a gun never refills its pools (owner, 2026-12-03).
        internal const string PoolPrefix = "DoomerfallGunPool";
        const string PoolStatePrefix = "DoomerfallGunMagicPool";
        internal const int PoolSlots = DoomerfallGunEnchants.Slots;
        internal const int EnchantSlots = 10;                            // Daggerfall's SetEnchantments maximum
        internal const int NameTokens = DoomerfallDoomItem.MaxNameBytes / 3;

        internal static bool IsCarry(string cls)
        {
            return cls != null && (cls.StartsWith(EnchantPrefix) || cls == ConditionClass || cls.StartsWith(NamePrefix) || cls == AmmoTierClass || cls.StartsWith(PoolPrefix));
        }

        // The tokens of a gun, as (class, amount).
        internal static List<KeyValuePair<string, uint>> Lines(DoomerfallDoomItem gun)
        {
            List<KeyValuePair<string, uint>> lines = new List<KeyValuePair<string, uint>>();
            if (gun == null || !gun.IsGun)
                return lines;
            DaggerfallEnchantment[] magic = gun.LegacyEnchantments;
            for (int i = 0, slot = 0; magic != null && i < magic.Length && slot < EnchantSlots; i++)
                if (magic[i].type != EnchantmentTypes.None)
                    lines.Add(new KeyValuePair<string, uint>(EnchantPrefix + slot++, ((uint)((int)magic[i].type + 1) << 16) | (ushort)magic[i].param));
            if (gun.maxCondition > 0 && gun.maxCondition < 0x8000)
                lines.Add(new KeyValuePair<string, uint>(ConditionClass, (uint)UnityEngine.Mathf.Clamp(gun.currentCondition, 0, gun.maxCondition) | (uint)gun.maxCondition << 16));
            int ammoType, ammoTier;
            if (gun.TryGetAmmoTier(out ammoType, out ammoTier))
                lines.Add(new KeyValuePair<string, uint>(AmmoTierClass, gun.typeDependentData));
            byte[] name = Encoding.UTF8.GetBytes(gun.NamePattern);
            for (int t = 0; t * 3 < name.Length && t < NameTokens; t++)
            {
                uint amount = 0;
                for (int b = 0; b < 3 && t * 3 + b < name.Length; b++)
                    amount |= (uint)name[t * 3 + b] << (8 * b);
                lines.Add(new KeyValuePair<string, uint>(NamePrefix + t, amount));
            }
            return lines;
        }

        // Puts the carried tokens back on a gun just taken. Tokens it does not carry leave the new gun as Create made it.
        internal static void Apply(DoomerfallDoomItem gun, Dictionary<string, uint> carried)
        {
            if (gun == null || !gun.IsGun || carried == null || carried.Count == 0)
                return;
            List<DaggerfallEnchantment> magic = new List<DaggerfallEnchantment>();
            uint amount;
            for (int i = 0; i < EnchantSlots; i++)
                if (carried.TryGetValue(EnchantPrefix + i, out amount) && amount >> 16 > 0)
                    magic.Add(new DaggerfallEnchantment { type = (EnchantmentTypes)((int)(amount >> 16) - 1), param = (short)(amount & 0xFFFF) });
            if (magic.Count > 0)
                gun.SetCarriedMagic(magic.ToArray());
            if (carried.TryGetValue(ConditionClass, out amount) && amount >> 16 > 0)
            {
                gun.maxCondition = (int)(amount >> 16);
                gun.currentCondition = UnityEngine.Mathf.Min((int)(amount & 0xFFFF), gun.maxCondition);
            }
            List<byte> name = new List<byte>();
            for (int t = 0; t < NameTokens && carried.TryGetValue(NamePrefix + t, out amount); t++)
                for (int b = 0; b < 3; b++)
                {
                    byte c = (byte)(amount >> (8 * b));
                    if (c != 0)
                        name.Add(c);
                }
            if (name.Count > 0)
                gun.NamePattern = Encoding.UTF8.GetString(name.ToArray());
            if (carried.TryGetValue(AmmoTierClass, out amount) && amount >= 16 && amount <= 0xFF)
                gun.typeDependentData = (byte)amount;
            // The pools go back into the gun's state, replacing any there, where DrawGun hands them to Doom (EquipState).
            List<string> state = new List<string>();
            foreach (string line in (gun.GunState ?? "").Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
                if (!line.StartsWith(PoolStatePrefix))
                    state.Add(line);
            int pools = 0;
            for (int k = 0; k < PoolSlots; k++)
                if (carried.TryGetValue(PoolPrefix + k, out amount) && amount > 0 && amount <= int.MaxValue)
                {
                    state.Add(PoolStatePrefix + k + "=" + amount);
                    pools++;
                }
            if (pools > 0)
                gun.GunState = string.Join(";", state.ToArray());
        }

        // For the inventory translation (backlog inventory-translation.md, not built): a gun made from a Daggerfall magic
        // weapon keeps its enchantments and its Daggerfall name, a MAGIC.DEF pattern ("%it of Sparks" names the gun
        // "Elven Battle Rifle of Sparks") or the name a player gave it in the item maker. A plain weapon's template name is
        // not kept: the gun has its own.
        internal static void TakeDaggerfallIdentity(DoomerfallDoomItem gun, DaggerfallWorkshop.Game.Items.DaggerfallUnityItem weapon)
        {
            if (gun == null || !gun.IsGun || weapon == null || !weapon.HasLegacyEnchantments)
                return;
            // MAGIC.DEF items fill all ten slots, the unused ones with None; the gun keeps only the real ones.
            gun.SetCarriedMagic(Array.FindAll(weapon.LegacyEnchantments, e => e.type != EnchantmentTypes.None));
            string pattern = weapon.shortName ?? "";
            if (pattern.Contains("%it") || (pattern.Length > 0 && pattern != weapon.ItemTemplate.name))
                gun.NamePattern = pattern;
        }
    }
}
