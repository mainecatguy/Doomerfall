// Doomerfall: a compact, exact text form of a list of Daggerfall items (ItemData_v1[]) for the death and pile ledgers.
//
// Daggerfall's own item JSON writes every field of every item, about 800 bytes each, mostly zeros and nulls. This
// form writes, per item, one bit mask of the fields that differ from a new ItemData_v1, then only those values as
// variable-length integers (zigzag for signed ones), raw float bits, and length-prefixed UTF-8 strings. The rare
// nested fields (custom enchantments, a quest item's symbol, repair data) are kept as Daggerfall's own JSON for that
// field. The bytes are base64 text, so the ledgers stay JSON.
//
// The text is "b" + base64. "" is an empty list. A null list stays null (the field is left out by the caller). If
// ItemData_v1 ever gains or loses a field, the field list below no longer covers it, so the codec writes "j" +
// Daggerfall's full JSON instead (the ledgers' log lines say so through Form): exact, only larger.

using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.Serialization;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallItemCodec
    {
        const byte Version = 1;
        const int FieldCount = 34;   // public fields of ItemData_v1 that the masks below cover
        static readonly ItemData_v1 Defaults = new ItemData_v1();
        static readonly bool Covered = typeof(ItemData_v1).GetFields(BindingFlags.Public | BindingFlags.Instance).Length == FieldCount;

        /// <summary>"compact", or a warning for the ledgers' log lines when ItemData_v1 changed shape and full JSON is written.</summary>
        internal static string Form { get { return Covered ? "compact" : "FULL JSON (ItemData_v1 changed shape; update DoomerfallItemCodec)"; } }

        /// <summary>The compact text of a list of items. Null stays null.</summary>
        internal static string Pack(ItemData_v1[] items)
        {
            if (items == null)
                return null;
            if (items.Length == 0)
                return string.Empty;
            if (!Covered)
                return "j" + SaveLoadManager.Serialize(typeof(ItemData_v1[]), items, false);
            using (MemoryStream stream = new MemoryStream())
            {
                Writer w = new Writer(stream);
                stream.WriteByte(Version);
                w.U((ulong)items.Length);
                foreach (ItemData_v1 item in items)
                    Write(w, item);
                return "b" + Convert.ToBase64String(stream.GetBuffer(), 0, (int)stream.Length);
            }
        }

        /// <summary>The items of a compact text. Null gives null, "" an empty list. Throws on text it cannot read.</summary>
        internal static ItemData_v1[] Unpack(string text)
        {
            if (text == null)
                return null;
            if (text.Length == 0)
                return new ItemData_v1[0];
            if (text[0] == 'j')
                return (ItemData_v1[])SaveLoadManager.Deserialize(typeof(ItemData_v1[]), text.Substring(1));
            if (text[0] != 'b')
                throw new FormatException("itemcodec: unknown item list form '" + text[0] + "'");
            byte[] bytes = Convert.FromBase64String(text.Substring(1));
            Reader r = new Reader(bytes);
            if (r.Byte() != Version)
                throw new FormatException("itemcodec: unknown item list version " + bytes[0]);
            ItemData_v1[] items = new ItemData_v1[checked((int)r.U())];
            for (int i = 0; i < items.Length; i++)
                items[i] = Read(r);
            if (r.At != bytes.Length)
                throw new FormatException("itemcodec: " + (bytes.Length - r.At) + " bytes left over");
            return items;
        }

        static void Write(Writer w, ItemData_v1 d)
        {
            ItemData_v1 z = Defaults;
            ulong mask = 0;
            int bit = 0;
            Action<bool> has = differs => { if (differs) mask |= 1UL << bit; bit++; };
            has(d.uid != z.uid);
            has(d.shortName != z.shortName);
            has(d.nativeMaterialValue != z.nativeMaterialValue);
            has(d.dyeColor != z.dyeColor);
            has(FloatBits(d.weightInKg) != FloatBits(z.weightInKg));
            has(d.drawOrder != z.drawOrder);
            has(d.value1 != z.value1);
            has(d.value2 != z.value2);
            has(d.hits1 != z.hits1);
            has(d.hits2 != z.hits2);
            has(d.hits3 != z.hits3);
            has(d.stackCount != z.stackCount);
            has(d.enchantmentPoints != z.enchantmentPoints);
            has(d.message != z.message);
            has(d.legacyMagic != null);
            has(d.customMagic != null);
            has(d.playerTextureArchive != z.playerTextureArchive);
            has(d.playerTextureRecord != z.playerTextureRecord);
            has(d.worldTextureArchive != z.worldTextureArchive);
            has(d.worldTextureRecord != z.worldTextureRecord);
            has(d.itemGroup != z.itemGroup);
            has(d.groupIndex != z.groupIndex);
            has(d.currentVariant != z.currentVariant);
            has(d.isQuestItem != z.isQuestItem);
            has(d.questUID != z.questUID);
            has(d.questItemSymbol != null);
            has(d.trappedSoulType != z.trappedSoulType);
            has(d.className != z.className);
            has(d.poisonType != z.poisonType);
            has(d.potionRecipe != z.potionRecipe);
            has(d.repairData != null);
            has(d.timeForItemToDisappear != z.timeForItemToDisappear);
            has(d.timeHealthLeechLastUsed != z.timeHealthLeechLastUsed);
            has(d.artifactIndexBitfield != z.artifactIndexBitfield);
            w.U(mask);
            bit = 0;
            Func<bool> next = () => (mask & (1UL << bit++)) != 0;
            if (next()) w.U(d.uid);
            if (next()) w.Str(d.shortName);
            if (next()) w.I(d.nativeMaterialValue);
            if (next()) w.I((int)d.dyeColor);
            if (next()) w.Fixed(FloatBits(d.weightInKg));
            if (next()) w.I(d.drawOrder);
            if (next()) w.I(d.value1);
            if (next()) w.I(d.value2);
            if (next()) w.I(d.hits1);
            if (next()) w.I(d.hits2);
            if (next()) w.I(d.hits3);
            if (next()) w.I(d.stackCount);
            if (next()) w.I(d.enchantmentPoints);
            if (next()) w.I(d.message);
            if (next())
            {
                w.U((ulong)d.legacyMagic.Length);
                foreach (int v in d.legacyMagic)
                    w.I(v);
            }
            if (next()) w.Str(SaveLoadManager.Serialize(typeof(CustomEnchantment[]), d.customMagic, false));
            if (next()) w.I(d.playerTextureArchive);
            if (next()) w.I(d.playerTextureRecord);
            if (next()) w.I(d.worldTextureArchive);
            if (next()) w.I(d.worldTextureRecord);
            if (next()) w.I((int)d.itemGroup);
            if (next()) w.I(d.groupIndex);
            if (next()) w.I(d.currentVariant);
            next();   // isQuestItem: the bit is the value
            if (next()) w.U(d.questUID);
            if (next()) w.Str(SaveLoadManager.Serialize(typeof(Symbol), d.questItemSymbol, false));
            if (next()) w.I((int)d.trappedSoulType);
            if (next()) w.Str(d.className);
            if (next()) w.I((int)d.poisonType);
            if (next()) w.I(d.potionRecipe);
            if (next()) w.Str(SaveLoadManager.Serialize(typeof(ItemRepairData_v1), d.repairData, false));
            if (next()) w.U(d.timeForItemToDisappear);
            if (next()) w.U(d.timeHealthLeechLastUsed);
            if (next()) w.I(d.artifactIndexBitfield);
        }

        static ItemData_v1 Read(Reader r)
        {
            ItemData_v1 d = new ItemData_v1();
            ulong mask = r.U();
            if (mask >> FieldCount != 0)
                throw new FormatException("itemcodec: unknown item fields in mask " + mask.ToString("x"));
            int bit = 0;
            Func<bool> next = () => (mask & (1UL << bit++)) != 0;
            if (next()) d.uid = r.U();
            if (next()) d.shortName = r.Str();
            if (next()) d.nativeMaterialValue = r.I();
            if (next()) d.dyeColor = (DyeColors)r.I();
            if (next()) d.weightInKg = BitConverter.ToSingle(BitConverter.GetBytes(r.Fixed()), 0);
            if (next()) d.drawOrder = r.I();
            if (next()) d.value1 = r.I();
            if (next()) d.value2 = r.I();
            if (next()) d.hits1 = r.I();
            if (next()) d.hits2 = r.I();
            if (next()) d.hits3 = r.I();
            if (next()) d.stackCount = r.I();
            if (next()) d.enchantmentPoints = r.I();
            if (next()) d.message = r.I();
            if (next())
            {
                d.legacyMagic = new int[checked((int)r.U())];
                for (int i = 0; i < d.legacyMagic.Length; i++)
                    d.legacyMagic[i] = r.I();
            }
            if (next()) d.customMagic = (CustomEnchantment[])SaveLoadManager.Deserialize(typeof(CustomEnchantment[]), r.Str());
            if (next()) d.playerTextureArchive = r.I();
            if (next()) d.playerTextureRecord = r.I();
            if (next()) d.worldTextureArchive = r.I();
            if (next()) d.worldTextureRecord = r.I();
            if (next()) d.itemGroup = (ItemGroups)r.I();
            if (next()) d.groupIndex = r.I();
            if (next()) d.currentVariant = r.I();
            if (next()) d.isQuestItem = !Defaults.isQuestItem;
            if (next()) d.questUID = r.U();
            if (next()) d.questItemSymbol = (Symbol)SaveLoadManager.Deserialize(typeof(Symbol), r.Str());
            if (next()) d.trappedSoulType = (MobileTypes)r.I();
            if (next()) d.className = r.Str();
            if (next()) d.poisonType = (Poisons)r.I();
            if (next()) d.potionRecipe = r.I();
            if (next()) d.repairData = (ItemRepairData_v1)SaveLoadManager.Deserialize(typeof(ItemRepairData_v1), r.Str());
            if (next()) d.timeForItemToDisappear = checked((uint)r.U());
            if (next()) d.timeHealthLeechLastUsed = checked((uint)r.U());
            if (next()) d.artifactIndexBitfield = r.I();
            return d;
        }

        static uint FloatBits(float f)
        {
            return BitConverter.ToUInt32(BitConverter.GetBytes(f), 0);
        }

        struct Writer
        {
            readonly MemoryStream s;
            internal Writer(MemoryStream stream) { s = stream; }

            internal void U(ulong v)
            {
                while (v >= 0x80)
                {
                    s.WriteByte((byte)(v | 0x80));
                    v >>= 7;
                }
                s.WriteByte((byte)v);
            }

            internal void I(int v) { U((uint)((v << 1) ^ (v >> 31))); }

            internal void Fixed(uint v)
            {
                for (int i = 0; i < 4; i++)
                    s.WriteByte((byte)(v >> (8 * i)));
            }

            internal void Str(string v)
            {
                byte[] b = Encoding.UTF8.GetBytes(v);
                U((ulong)b.Length);
                s.Write(b, 0, b.Length);
            }
        }

        sealed class Reader
        {
            readonly byte[] b;
            internal int At;
            internal Reader(byte[] bytes) { b = bytes; }

            internal byte Byte()
            {
                if (At >= b.Length)
                    throw new FormatException("itemcodec: item list ends early");
                return b[At++];
            }

            internal ulong U()
            {
                ulong v = 0;
                for (int shift = 0; shift < 64; shift += 7)
                {
                    byte x = Byte();
                    v |= (ulong)(x & 0x7f) << shift;
                    if (x < 0x80)
                        return v;
                }
                throw new FormatException("itemcodec: number too long");
            }

            internal int I()
            {
                uint u = checked((uint)U());
                return (int)(u >> 1) ^ -(int)(u & 1);
            }

            internal uint Fixed()
            {
                uint v = 0;
                for (int i = 0; i < 4; i++)
                    v |= (uint)Byte() << (8 * i);
                return v;
            }

            internal string Str()
            {
                int n = checked((int)U());
                if (n > b.Length - At)
                    throw new FormatException("itemcodec: string runs past the end");
                string v = Encoding.UTF8.GetString(b, At, n);
                At += n;
                return v;
            }
        }
    }
}
