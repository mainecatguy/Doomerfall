// Doomerfall: Soul Trap (goal magic 5; owner, gamedesign/decisions/20261204-soul-trap-low-priority-owner.md). Soul Trap
// is a spell on enemies (DoomerfallCrowdSpells, Dfb.CROWD_SOUL_TRAP). When a trapped Doom monster dies, Doom sends its
// soul (DFB_KIND_MAGIC, DFB_MAGIC_SOUL): the monster's Doom name and its soul value in Daggerfall's enchantment points
// (DoomerfallSouls.zs). The soul is the Doom monster the player saw, not a Daggerfall enemy (owner, 2026-12-04).
// It fills an empty Azura's Star first, then an empty soul gem, as SoulTrap.FillEmptyTrapItem does. With no empty gem the
// soul is lost: Daggerfall would keep the monster alive at 1 health, but Doom owns the fight, so it dies.
// Azura's Star works as Daggerfall's reusable gem: while it is equipped and empty, the player's kills fill it
// (DFB_MAGIC_SOUL_STAR), and using it releases the soul (AzurasStarEffect, unchanged).
//
// A Doom soul is stored as a MobileTypes value past Daggerfall's monsters: Base + its value. The gem keeps the monster's
// name in its shortName after NameTag, saved with the item; ItemHelper shows it as "Soul gem (Imp)". The item maker's
// Soul Bound lists each Doom soul held with the value as its points (SoulBound calls Enchantments and RemoveFilled).

using System.Collections.Generic;
using DaggerfallConnect.FallExe;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallSouls
    {
        internal const int Base = 10000;        // a Doom soul worth 0 points; Daggerfall's monsters end at 42, its classes at 146
        internal const int MaxValue = 8000;     // a Daedra Lord's soul, Daggerfall's largest
        const string NameTag = "|soul:";

        internal static bool IsDoomSoul(int type) { return type >= Base && type <= Base + MaxValue; }
        internal static bool IsDoomSoul(MobileTypes type) { return IsDoomSoul((int)type); }

        static bool IsStar(DaggerfallUnityItem item)
        {
            return item != null && item.IsOfTemplate(ItemGroups.Jewellery, (int)Jewellery.Amulet) &&
                item.ContainsEnchantment(EnchantmentTypes.SpecialArtifactEffect, (short)ArtifactsSubTypes.Azuras_Star);
        }

        static bool IsGem(DaggerfallUnityItem item)
        {
            return item != null && item.IsOfTemplate(ItemGroups.MiscItems, (int)MiscItems.Soul_trap);
        }

        /// <summary>Azura's Star is equipped and empty. Runs each frame (DoomerfallMagic.Fill); allocates nothing.</summary>
        internal static bool StarWaiting(PlayerEntity player)
        {
            if (player == null || player.ItemEquipTable == null) return false;
            DaggerfallUnityItem a = player.ItemEquipTable.GetItem(EquipSlots.Amulet0);
            DaggerfallUnityItem b = player.ItemEquipTable.GetItem(EquipSlots.Amulet1);
            return (IsStar(a) && a.TrappedSoulType == MobileTypes.None) || (IsStar(b) && b.TrappedSoulType == MobileTypes.None);
        }

        /// <summary>DFB_KIND_MAGIC from Doom: false when it is not a soul, so DoomerfallMagic takes it.</summary>
        internal static bool OnEvent(DoomerfallBridge owner, DfbDoomItem ev)
        {
            if (ev.request != Dfb.MAGIC_SOUL && ev.request != Dfb.MAGIC_SOUL_STAR)
                return false;
            if (!GameManager.HasInstance || GameManager.Instance.PlayerEntity == null)
                return true;
            bool starOnly = ev.request == Dfb.MAGIC_SOUL_STAR;
            string name = DoomerfallDoomItems.ClassOf(ev);
            int value = (int)System.Math.Min(ev.status, (uint)MaxValue);
            DaggerfallUnityItem trap = EmptyTrap(starOnly);
            if (trap == null)
            {
                if (!starOnly)
                    DaggerfallUI.AddHUDText(TextManager.Instance.GetLocalizedText("trapNoneEmpty"));
                owner.LogLine(string.Format("souls: lost {0} (value {1}), no empty {2}", name, value, starOnly ? "Azura's Star" : "soul gem"));
                return true;
            }
            Fill(trap, name, value);
            DaggerfallUI.AddHUDText(TextManager.Instance.GetLocalizedText("trapSuccess"), 1.5f);
            owner.LogLine(string.Format("souls: trapped {0} (value {1}) in {2}{3}", name, value, IsStar(trap) ? "Azura's Star" : "a soul gem", starOnly ? " (worn star)" : ""));
            return true;
        }

        /// <summary>SoulTrap.FillEmptyTrapItem's order: an empty Azura's Star, then an empty soul gem.</summary>
        static DaggerfallUnityItem EmptyTrap(bool starOnly)
        {
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            foreach (DaggerfallUnityItem amulet in items.SearchItems(ItemGroups.Jewellery, (int)Jewellery.Amulet))
                if (IsStar(amulet) && amulet.TrappedSoulType == MobileTypes.None)
                    return amulet;
            if (starOnly)
                return null;
            foreach (DaggerfallUnityItem gem in items.SearchItems(ItemGroups.MiscItems, (int)MiscItems.Soul_trap))
                if (gem.TrappedSoulType == MobileTypes.None)
                    return gem;
            return null;
        }

        static string Plain(string shortName)
        {
            int at = shortName != null ? shortName.IndexOf(NameTag) : -1;
            return at < 0 ? shortName : shortName.Substring(0, at);
        }

        internal static void Fill(DaggerfallUnityItem trap, string name, int value)
        {
            trap.TrappedSoulType = (MobileTypes)(Base + UnityEngine.Mathf.Clamp(value, 0, MaxValue));
            trap.shortName = Plain(trap.shortName) + NameTag + (string.IsNullOrEmpty(name) ? "?" : name);
        }

        /// <summary>The Doom monster's name in a filled trap, or null.</summary>
        internal static string SoulName(DaggerfallUnityItem item)
        {
            if (item == null || !IsDoomSoul(item.TrappedSoulType) || item.shortName == null) return null;
            int at = item.shortName.IndexOf(NameTag);
            return at < 0 ? null : item.shortName.Substring(at + NameTag.Length);
        }

        /// <summary>ItemHelper.ResolveItemName: the name without the soul tag, and "(name)" while it holds a Doom soul.</summary>
        internal static string Shown(DaggerfallUnityItem item, string shortName)
        {
            if (shortName == null || shortName.IndexOf(NameTag) < 0) return shortName;
            string soul = SoulName(item);
            return soul != null ? string.Format("{0} ({1})", Plain(shortName), soul) : Plain(shortName);
        }

        /// <summary>The item info's line for a Soul Bound power with a Doom soul (its gem, and so its name, is gone).</summary>
        internal static string BoundName(int param)
        {
            return string.Format("Doom soul ({0} points)", param - Base);
        }

        static IEnumerable<DaggerfallUnityItem> Held()
        {
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            for (int i = 0; i < items.Count; i++)
            {
                DaggerfallUnityItem item = items.GetItem(i);
                if ((IsGem(item) || IsStar(item)) && IsDoomSoul(item.TrappedSoulType))
                    yield return item;
            }
        }

        /// <summary>SoulBound.GetEnchantmentSettings: one entry per Doom soul held (value and name), its value as points.</summary>
        internal static EnchantmentSettings[] Enchantments(string effectKey, string groupName)
        {
            var list = new List<EnchantmentSettings>();
            var seen = new HashSet<string>();
            foreach (DaggerfallUnityItem item in Held())
            {
                int type = (int)item.TrappedSoulType;
                string name = SoulName(item) ?? "Doom soul";
                if (!seen.Add(type + "|" + name))
                    continue;
                list.Add(new EnchantmentSettings()
                {
                    Version = 1,
                    EffectKey = effectKey,
                    ClassicType = EnchantmentTypes.SoulBound,
                    ClassicParam = (short)type,
                    PrimaryDisplayName = groupName,
                    SecondaryDisplayName = name,
                    EnchantCost = (short)-(type - Base),
                });
            }
            return list.ToArray();
        }

        /// <summary>SoulBound.RemoveFilledTrap: uses up a Doom soul (a gem first, then empties the star). False for
        /// Daggerfall's own souls.</summary>
        internal static bool RemoveFilled(int type)
        {
            if (!IsDoomSoul(type))
                return false;
            DaggerfallUnityItem star = null;
            foreach (DaggerfallUnityItem item in Held())
            {
                if ((int)item.TrappedSoulType != type) continue;
                if (IsGem(item)) { GameManager.Instance.PlayerEntity.Items.RemoveItem(item); return true; }
                if (star == null) star = item;
            }
            if (star != null)
            {
                star.TrappedSoulType = MobileTypes.None;
                star.shortName = Plain(star.shortName);
            }
            return true;
        }
    }
}
