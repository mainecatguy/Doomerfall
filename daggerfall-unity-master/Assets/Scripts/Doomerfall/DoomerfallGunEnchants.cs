// Doomerfall: Daggerfall's weapon enchantments on Doom guns (goal gunenchantments 01, owner design 2026-11-27).
//
// Daggerfall owns the enchantments, the gun's condition and the rule inputs; Doom owns the live pools
// (mods/doomerfall/src/zscript/DoomerfallGunMagic.zs). A damage enchantment is "Cast When Strikes" with a spell whose
// effects include Damage-Health. Each one goes to Doom with the held gun as DoomerfallGunMagic<Base|Plus|Info><k> state
// lines (the spell's two rolls, the player's level multiplier and the element), sent with the gun (DoomerfallHotkeys
// DrawGun) and again whenever they change while it is held (DFB_GUN_REFRESH). Doom reports the bonus points each one
// spent (DoomerfallGunSpent<k>), and each point wears the gun by 1/800,000 of the enchantment's point cost.
//
// A gun's condition is that of a longsword of its material (owner: 800 x material / 4 for the longsword class). The item
// maker shows a gun's damage spells at 3x, the damage each hit deals, while the point cost stays Daggerfall's: one 3x.

using System;
using System.Collections.Generic;
using System.Text;
using DaggerfallConnect;
using DaggerfallConnect.FallExe;
using TextFile = DaggerfallConnect.Arena2.TextFile;
using DaggerfallConnect.Save;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.Formulas;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallGunEnchants : MonoBehaviour
    {
        internal const int Slots = 8;              // DoomerfallGunMagic.zs
        internal const int HitFactor = 3;          // each hit deals 3x a Daggerfall roll
        internal const double WearPerPointCost = 1.0 / 800000.0;
        const string StatePrefix = "DoomerfallGunMagic";
        const string SpentPrefix = "DoomerfallGunSpent";
        // Two uses of existing gun events, kept out of bridge/doomerfall_bridge.h because its text is the bridge schema (a
        // change there needs a new bridge DLL and UZDoom): GUN_EQUIP status 5 sets the held gun's DoomerfallGunMagic lines
        // sent just before and changes nothing else (DoomerfallGuns.zs FlagRefresh); GUN_STATE from Doom with request 0
        // and class DoomerfallGunSpent<k> reports enchantment k's spent points. dd_items.cpp passes both through as is.
        const uint GunRefresh = 5;
        static readonly short[] ConditionByMaterial = { 4, 6, 6, 8, 12, 16, 20, 24, 28, 32 }; // ItemBuilder.conditionMultipliersByMaterial

        // One Cast When Strikes power of a gun.
        internal struct Magic
        {
            public string name;
            public int spell, cost, element;
            public int baseMin, baseMax, plusMin, plusMax, mult;
            public bool damage; // a Damage-Health spell: works on guns
            public int Min { get { return HitFactor * (baseMin + plusMin * mult); } }
            public int Max { get { return HitFactor * (baseMax + plusMax * mult); } }
        }

        static DoomerfallGunEnchants instance;
        DoomerfallBridge bridge;
        DoomerfallHotkeys hotkeys;
        ulong sentUid;
        string sentSpec;                           // the spec lines Doom has for the held gun, or null for unknown
        float nextCheck;
        uint nextRequest = 0x20000000;             // apart from hotkey and drop requests
        readonly Dictionary<ulong, double> wearCarry = new Dictionary<ulong, double>();

        internal void Init(DoomerfallBridge owner, DoomerfallHotkeys keys)
        {
            instance = this;
            bridge = owner;
            hotkeys = keys;
            SaveLoadManager.OnLoad += OnLoad;
        }

        void OnDestroy()
        {
            SaveLoadManager.OnLoad -= OnLoad;
            if (instance == this)
                instance = null;
        }

        void OnLoad(SaveData_v1 data) { sentSpec = null; wearCarry.Clear(); }

        // ---- Rules ----

        internal static bool IsGun(DaggerfallUnityItem item)
        {
            DoomerfallDoomItem doom = item as DoomerfallDoomItem;
            return doom != null && doom.IsGun;
        }

        static ItemTemplate? longsword;
        internal static ItemTemplate Longsword
        {
            get
            {
                ItemHelper helper = DaggerfallUnity.Instance.ItemHelper;
                if (!longsword.HasValue)
                    longsword = helper.GetItemTemplate(ItemGroups.Weapons, helper.GetGroupIndex(ItemGroups.Weapons, (int)Weapons.Longsword));
                return longsword.Value;
            }
        }

        // A gun with no condition yet (new, or saved before guns had one) gets a longsword's for its material.
        internal static void EnsureCondition(DoomerfallDoomItem gun)
        {
            if (!gun.IsGun || gun.maxCondition > 0)
                return;
            gun.maxCondition = Longsword.hitPoints * ConditionByMaterial[(int)gun.Material] / 4;
            gun.currentCondition = gun.maxCondition;
        }

        // The item maker's enchantment power of a gun: a longsword's of the same material (FormulaHelper.GetItemEnchantmentPower).
        internal static int EnchantmentPower(DoomerfallDoomItem gun)
        {
            int basePower = Longsword.enchantmentPoints;
            return basePower + Mathf.FloorToInt(basePower * FormulaHelper.GetWeaponEnchantmentMultiplier(gun.Material));
        }

        internal static bool Broken(DaggerfallUnityItem gun) { return gun.maxCondition > 0 && gun.currentCondition <= 0; }

        // A Cast When Strikes spell as a gun uses it, at the player's level.
        internal static bool TryRead(int spellId, out Magic m)
        {
            m = new Magic { spell = spellId };
            EntityEffectBroker broker = GameManager.Instance.EntityEffectBroker;
            SpellRecord.SpellRecordData record;
            EffectBundleSettings bundle;
            if (!broker.GetClassicSpellRecord(spellId, out record) || !broker.ClassicSpellRecordDataToEffectBundleSettings(record, BundleTypes.Spell, out bundle))
                return false;
            m.name = TextManager.Instance.GetLocalizedSpellName(spellId);
            m.element = (int)bundle.ElementType;
            IEntityEffect template = broker.GetEffectTemplate(CastWhenStrikes.EffectKey);
            EnchantmentSettings? settings = template != null ? template.GetEnchantmentSettings(new EnchantmentParam { ClassicParam = (short)spellId }) : null;
            m.cost = settings.HasValue ? settings.Value.EnchantCost : 0;
            foreach (EffectEntry e in bundle.Effects ?? new EffectEntry[0])
            {
                if (e.Key != DamageHealth.EffectKey)
                    continue;
                int level = GameManager.Instance.PlayerEntity.Level;
                m.damage = true;
                m.baseMin = e.Settings.MagnitudeBaseMin;
                m.baseMax = e.Settings.MagnitudeBaseMax;
                m.plusMin = e.Settings.MagnitudePlusMin;
                m.plusMax = e.Settings.MagnitudePlusMax;
                m.mult = e.Settings.MagnitudePerLevel > 0 ? level / e.Settings.MagnitudePerLevel : 0; // EntityEffect.GetMagnitude
                break;
            }
            return true;
        }

        // The gun's Cast When Strikes powers in item order; the damage ones are slots 0, 1, ... in that order.
        internal static List<Magic> Read(DaggerfallUnityItem gun)
        {
            List<Magic> list = new List<Magic>();
            if (gun.LegacyEnchantments == null)
                return list;
            foreach (DaggerfallEnchantment e in gun.LegacyEnchantments)
            {
                Magic m;
                if (e.type == EnchantmentTypes.CastWhenStrikes && TryRead(e.param, out m))
                    list.Add(m);
            }
            return list;
        }

        static List<Magic> DamageSlots(DaggerfallUnityItem gun)
        {
            List<Magic> slots = new List<Magic>();
            if (Broken(gun))
                return slots; // a broken gun's enchantments do nothing until it is repaired
            foreach (Magic m in Read(gun))
                if (m.damage && slots.Count < Slots)
                    slots.Add(m);
            return slots;
        }

        static string ElementName(int element)
        {
            switch (element)
            {
                case 1: return "fire";
                case 2: return "frost";
                case 4: return "poison";
                case 8: return "shock";
                case 16: return "magic";
            }
            return "";
        }

        // The spec lines of the gun's damage enchantments, "class=amount" joined by ';'. Every slot is listed, an unused
        // one as 0, so a refresh clears what is gone.
        internal static string Spec(DaggerfallUnityItem gun)
        {
            List<Magic> slots = DamageSlots(gun);
            StringBuilder s = new StringBuilder();
            for (int k = 0; k < Slots; k++)
            {
                bool on = k < slots.Count;
                Magic m = on ? slots[k] : new Magic();
                if (s.Length > 0) s.Append(';');
                s.AppendFormat("{0}Base{1}={2};{0}Plus{1}={3};{0}Info{1}={4}", StatePrefix, k,
                    on ? Pack(m.baseMin, m.baseMax) : 0, on ? Pack(m.plusMin, m.plusMax) : 0, on ? Mathf.Clamp(m.mult, 0, 255) | (m.element & 0xff) << 8 | 1 << 16 : 0);
            }
            return s.ToString();
        }

        static int Pack(int lo, int hi) { return Mathf.Clamp(lo, 0, 4095) | Mathf.Clamp(hi, 0, 4095) << 12; }

        // The state DrawGun sends with a gun: its stored state without old spec lines, then fresh ones. The pools in the
        // stored state stay (a pool line missing means a new, full pool).
        internal static string EquipState(DoomerfallDoomItem gun)
        {
            List<string> lines = new List<string>();
            foreach (string line in (gun.GunState ?? "").Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
                if (!line.StartsWith(StatePrefix) || line.StartsWith(StatePrefix + "Pool"))
                    lines.Add(line);
            string spec = Spec(gun);
            if (instance != null)
            {
                instance.sentUid = gun.UID;
                instance.sentSpec = spec;
            }
            return spec.Length > 0 && lines.Count > 0 ? string.Join(";", lines.ToArray()) + ";" + spec : (lines.Count > 0 ? string.Join(";", lines.ToArray()) : spec);
        }

        // ---- Item maker ----

        const short VampiricWhenStrikes = 1;       // VampiricEffect.Params.WhenStrikes, private there

        // Whether the item maker offers this enchantment for the item. A gun is not offered what does nothing on it yet
        // (owner, 2026-12-03): Potent Vs, Low Damage Vs, Vampiric when strikes, and Cast When Strikes without a damage
        // spell. Guns that already have one keep it.
        internal static bool Offers(DaggerfallUnityItem item, EnchantmentSettings e)
        {
            if (!IsGun(item))
                return true;
            if (e.EffectKey == PotentVs.EffectKey || e.EffectKey == LowDamageVs.EffectKey)
                return false;
            if (e.EffectKey == VampiricEffect.EffectKey)
                return e.ClassicParam != VampiricWhenStrikes;
            if (e.EffectKey != CastWhenStrikes.EffectKey)
                return true;
            Magic m;
            return string.IsNullOrEmpty(e.CustomParam) && TryRead(e.ClassicParam, out m) && m.damage; // guns read classic spells only
        }

        // ---- Display ----

        // The item maker's secondary list: a gun's damage spells with the damage each hit deals at the player's level.
        internal static string PickerName(DaggerfallUnityItem item, EnchantmentSettings e)
        {
            Magic m;
            if (!IsGun(item) || e.EffectKey != CastWhenStrikes.EffectKey || !string.IsNullOrEmpty(e.CustomParam) || !TryRead(e.ClassicParam, out m))
                return e.SecondaryDisplayName;
            return m.damage ? string.Format("{0} {1}-{2}", e.SecondaryDisplayName, m.Min, m.Max) : e.SecondaryDisplayName;
        }

        // The item maker's name box: a gun's name, not its stored Doom state.
        internal static string MakerName(DaggerfallUnityItem item)
        {
            return item == null ? string.Empty : IsGun(item) ? item.ItemName : item.shortName;
        }

        // Lines for a gun's info box: its condition, each Cast When Strikes power, then every other power by the name
        // Daggerfall's own info gives it (%mpw: "Vampiric effect when strikes", "Cast when held: Light"), with no claim about
        // what it does on a gun.
        internal static List<string> InfoLines(DoomerfallDoomItem gun)
        {
            List<string> lines = new List<string>();
            if (gun.maxCondition > 0)
                lines.Add(string.Format("Condition: {0}%", gun.ConditionPercentage));
            foreach (Magic m in Read(gun))
                lines.Add(m.damage ? string.Format("{0}: {1}-{2} {3} damage per hit", m.name, m.Min, m.Max, ElementName(m.element)) : m.name + ": no effect on guns yet");
            DaggerfallEnchantment[] magic = gun.LegacyEnchantments;
            if (magic == null || magic.Length == 0 || !gun.IsIdentified)
                return lines;
            // %mpw gives one text token per power, in item order, up to the first None.
            List<string> names = new List<string>();
            foreach (TextFile.Token t in gun.GetMacroDataSource().MagicPowers(TextFile.Formatting.Nothing) ?? new TextFile.Token[0])
                if (t.formatting == TextFile.Formatting.Text)
                    names.Add(t.text.Trim());
            for (int i = 0; i < magic.Length && i < names.Count && magic[i].type != EnchantmentTypes.None; i++)
                if (magic[i].type != EnchantmentTypes.CastWhenStrikes)
                    lines.Add(names[i]); // named only: whether each works on a gun is not checked (Feather Weight does change weight)
            return lines;
        }

        // ---- Bridge ----

        // A DoomerfallGunSpent<k> line (request 0) from Doom. True when it was one.
        internal static bool OnSpent(uint request, uint points, string cls)
        {
            if (request != 0 || cls == null || !cls.StartsWith(SpentPrefix))
                return false;
            int k;
            if (instance == null || !int.TryParse(cls.Substring(SpentPrefix.Length), out k))
                return true;
            instance.Wear(k, (int)points);
            return true;
        }

        void Wear(int slot, int points)
        {
            DoomerfallDoomItem gun = hotkeys != null ? hotkeys.ActiveGun : null;
            List<Magic> slots = gun != null ? DamageSlots(gun) : null;
            if (gun == null || slot < 0 || slot >= slots.Count || points <= 0)
            {
                bridge.LogLine(string.Format("gunmagic: {0} points spent by slot {1}, but the held gun has no such enchantment", points, slot));
                return;
            }
            double carry;
            wearCarry.TryGetValue(gun.UID, out carry);
            carry += points * slots[slot].cost * WearPerPointCost;
            int whole = (int)carry;
            wearCarry[gun.UID] = carry - whole;
            int before = gun.currentCondition;
            if (whole > 0)
                gun.LowerCondition(whole, GameManager.Instance.PlayerEntity); // a gun at 0 is broken, not destroyed
            bridge.LogLine(string.Format("gunmagic: \"{0}\" slot {1} ({2}, cost {3}) spent {4} points: condition {5} -> {6} of {7}, carry {8:F4}",
                gun.ItemName, slot, slots[slot].name, slots[slot].cost, points, before, gun.currentCondition, gun.maxCondition, wearCarry[gun.UID]));
        }

        // The held gun's spec lines changed (enchanted in hand, a level up, broken or repaired): Doom gets the new ones.
        void Update()
        {
            if (Time.unscaledTime < nextCheck || hotkeys == null || hotkeys.SwapInFlight || !GameManager.HasInstance || !GameManager.Instance.IsPlayingGame())
                return;
            nextCheck = Time.unscaledTime + 0.5f;
            DoomerfallDoomItem gun = hotkeys.ActiveGun;
            if (gun == null)
                return;
            string spec = Spec(gun);
            if (gun.UID == sentUid && spec == sentSpec)
                return;
            uint request = nextRequest++;
            foreach (string line in spec.Split(';'))
            {
                int eq = line.IndexOf('=');
                Send(Dfb.KIND_GUN_STATE, request, uint.Parse(line.Substring(eq + 1)), line.Substring(0, eq));
            }
            Send(Dfb.KIND_GUN_EQUIP, request, GunRefresh, "");
            bridge.LogLine(string.Format("gunmagic: refresh \"{0}\" (request {1}): {2}", gun.ItemName, request, Describe(gun)));
            sentUid = gun.UID;
            sentSpec = spec;
        }

        internal static string Describe(DaggerfallUnityItem gun)
        {
            List<string> parts = new List<string>();
            foreach (Magic m in Read(gun))
                parts.Add(string.Format("{0} {1}{2}-{3} {4} cost {5}", m.name, m.damage ? "" : "(no gun effect) ", m.Min, m.Max, ElementName(m.element), m.cost));
            return string.Format("{0} power(s) [{1}], condition {2}/{3}{4}", parts.Count, string.Join(", ", parts.ToArray()), gun.currentCondition, gun.maxCondition, Broken(gun) ? " broken" : "");
        }

        void Send(ushort kind, uint request, uint status, string cls)
        {
            DfbEvent e = default(DfbEvent);
            e.kind = kind;
            e.tic = (uint)Time.frameCount;
            e.doomItem.request = request;
            e.doomItem.status = status;
            byte[] name = Encoding.UTF8.GetBytes(cls);
            e.doomItem.SetCls(name, Math.Min(name.Length, 39));
            bridge.Send(ref e);
        }
    }
}
