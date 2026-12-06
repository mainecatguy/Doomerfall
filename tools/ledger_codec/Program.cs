// Offline test of the compact death and pile records (DoomerfallItemCodec), run by ledger_codec.py.
//
// Loads a built Daggerfall Unity's Assembly-CSharp.dll and calls the game's own ledger code by reflection:
// DoomerfallItems.Packed/Unpacked and DoomerfallMonsters.Packed/UnpackDrops, with Daggerfall's own FullSerializer.
//   1. Old-format ledgers from a real save (save41) are read, written compact, and read back. Every pile's and every
//      death's contents must be identical, field by field (floats by their bits), and a second write must give the
//      same text.
//   2. The same ledgers partly looted (some items taken from many piles and drops, some emptied, one null) and with
//      synthetic items that set every ItemData_v1 field to awkward values (nested enchantments, quest symbol, repair
//      data, extremes, NaN, -0, unicode) go through the same round trip.
// Prints sizes before and after. Exit code 0 only if every check passed.

using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;

static class Program
{
    const BindingFlags Any = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static Type SaveLoad, Item, ItemArray, Items, ItemsLedger, Monsters, MonstersLedger, Death, Codec;
    static int checks, fails;

    static int Main(string[] args)
    {
        if (args.Length < 4)
        {
            Console.WriteLine("usage: LedgerCodecTest <Managed folder> <DoomerfallItems.json> <DoomerfallMonsters.json> <out folder>");
            return 2;
        }
        string managed = args[0];
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string p = Path.Combine(managed, new AssemblyName(e.Name).Name + ".dll");
            return File.Exists(p) ? Assembly.LoadFrom(p) : null;
        };
        Assembly game = Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
        SaveLoad = game.GetType("DaggerfallWorkshop.Game.Serialization.SaveLoadManager", true);
        Item = game.GetType("DaggerfallWorkshop.Game.Serialization.ItemData_v1", true);
        ItemArray = Item.MakeArrayType();
        Items = game.GetType("DaggerfallWorkshop.Game.Doomerfall.DoomerfallItems", true);
        ItemsLedger = Items.GetNestedType("LedgerData", Any);
        Monsters = game.GetType("DaggerfallWorkshop.Game.Doomerfall.DoomerfallMonsters", true);
        MonstersLedger = Monsters.GetNestedType("LedgerData", Any);
        Death = Monsters.GetNestedType("Death", Any);
        Codec = game.GetType("DaggerfallWorkshop.Game.Doomerfall.DoomerfallItemCodec", true);
        Directory.CreateDirectory(args[3]);
        Console.WriteLine("codec form: " + Codec.GetProperty("Form", Any).GetValue(null));

        string itemsText = File.ReadAllText(args[1]);
        string monstersText = File.ReadAllText(args[2]);
        PilesRoundTrip("save's piles", itemsText, Path.Combine(args[3], "DoomerfallItems.json"), null);
        DeathsRoundTrip("save's deaths", monstersText, Path.Combine(args[3], "DoomerfallMonsters.json"), null);
        PilesRoundTrip("partly looted piles + synthetic items", itemsText, null, Loot);
        DeathsRoundTrip("partly looted drops + synthetic items", monstersText, null, Loot);
        BadInput();
        Console.WriteLine(string.Format("RESULT: {0} ({1} checks, {2} failed)", fails == 0 ? "PASS" : "FAIL", checks, fails));
        return fails == 0 ? 0 : 1;
    }

    // ---- piles ----

    static void PilesRoundTrip(string name, string oldText, string writeTo, Func<object, int, object> change)
    {
        Action<string> log = s => Console.WriteLine("  game log: " + s);
        object data = Call(Items, "Unpacked", oldText, new Dictionary<string, string>(), log);
        IDictionary piles = (IDictionary)Get(data, "piles");
        if (change != null)
        {
            int i = 0;
            foreach (string key in piles.Keys.Cast<string>().ToList())
                piles[key] = change(piles[key], i++);
            piles["synthetic|null"] = null;
            piles["synthetic|all fields"] = Synthetic();
        }
        string oldForm = change == null ? oldText : Ser(ItemsLedger, data);   // the changed ledger as the old code would write it
        Stopwatch watch = Stopwatch.StartNew();
        string newText = Ser(ItemsLedger, Call(Items, "Packed", data, new Dictionary<string, string>()));
        long packMs = watch.ElapsedMilliseconds;
        watch.Restart();
        object back = Call(Items, "Unpacked", newText, new Dictionary<string, string>(), log);
        long unpackMs = watch.ElapsedMilliseconds;
        IDictionary backPiles = (IDictionary)Get(back, "piles");
        Check(name + ": same pile count", backPiles.Count == piles.Count, piles.Count + " vs " + backPiles.Count);
        int items = 0, empty = 0, same = 0;
        foreach (string key in piles.Keys)
        {
            Array a = (Array)piles[key];
            items += a == null ? 0 : a.Length;
            empty += a == null || a.Length == 0 ? 1 : 0;
            if (backPiles.Contains(key) && Same(a, backPiles[key]))
                same++;
            else
                Check(name + ": pile " + key, false, "contents differ");
        }
        Check(name + ": every pile identical", same == piles.Count, same + " of " + piles.Count);
        Check(name + ": stocked dates identical", Ser(typeof(Dictionary<string, int>), Get(data, "stocked")) == Ser(typeof(Dictionary<string, int>), Get(back, "stocked")), "");
        string again = Ser(ItemsLedger, Call(Items, "Packed", back, new Dictionary<string, string>()));
        Check(name + ": second write identical", again == newText, again.Length + " vs " + newText.Length);
        Sizes(name, piles.Count, items, empty, oldForm.Length, newText.Length, "pile", packMs, unpackMs);
        if (writeTo != null)
            File.WriteAllText(writeTo, newText, new UTF8Encoding(false));
    }

    // ---- deaths ----

    static void DeathsRoundTrip(string name, string oldText, string writeTo, Func<object, int, object> change)
    {
        Action<string> log = s => Console.WriteLine("  game log: " + s);
        object data = Deser(MonstersLedger, oldText);
        Call(Monsters, "UnpackDrops", data, log);
        IDictionary deaths = (IDictionary)Get(data, "deaths");
        if (change != null)
        {
            int i = 0;
            foreach (object death in deaths.Values)
                Set(death, "drop", change(Get(death, "drop"), i++));
            object extra = Activator.CreateInstance(Death);
            Set(extra, "mapId", 7); Set(extra, "x", -3); Set(extra, "rolled", true); Set(extra, "drop", Synthetic());
            deaths["ffffffffffffffff"] = extra;
        }
        string oldForm = change == null ? oldText : Ser(MonstersLedger, data);
        Dictionary<string, string> reference = new Dictionary<string, string>();
        foreach (DictionaryEntry e in deaths)
            reference[(string)e.Key] = Ser(Death, e.Value);
        // As DoomerfallMonsters.WriteLedger does: a saved ledger holding each death's Packed form.
        object saved = Deser(MonstersLedger, Ser(MonstersLedger, data));
        IDictionary savedDeaths = (IDictionary)Get(saved, "deaths");
        Stopwatch watch = Stopwatch.StartNew();
        foreach (DictionaryEntry e in deaths)
            savedDeaths[e.Key] = Call(Monsters, "Packed", e.Value);
        string newText = Ser(MonstersLedger, saved);
        long packMs = watch.ElapsedMilliseconds;
        Check(name + ": no full item JSON left", !newText.Contains("\"shortName\""), "");
        watch.Restart();
        object back = Deser(MonstersLedger, newText);
        Call(Monsters, "UnpackDrops", back, log);
        long unpackMs = watch.ElapsedMilliseconds;
        IDictionary backDeaths = (IDictionary)Get(back, "deaths");
        Check(name + ": same death count", backDeaths.Count == deaths.Count, deaths.Count + " vs " + backDeaths.Count);
        int same = 0, items = 0, withDrop = 0;
        foreach (DictionaryEntry e in deaths)
        {
            Array drop = (Array)Get(e.Value, "drop");
            items += drop == null ? 0 : drop.Length;
            withDrop += drop != null && drop.Length > 0 ? 1 : 0;
            object b = backDeaths.Contains(e.Key) ? backDeaths[e.Key] : null;
            if (b != null && Same(drop, Get(b, "drop")) && Ser(Death, b) == reference[(string)e.Key])
                same++;
            else
                Check(name + ": death " + e.Key, false, "differs");
        }
        Check(name + ": every death identical (fields and drop)", same == deaths.Count, same + " of " + deaths.Count);
        object again = Deser(MonstersLedger, Ser(MonstersLedger, back));
        IDictionary againDeaths = (IDictionary)Get(again, "deaths");
        foreach (DictionaryEntry e in deaths)
            againDeaths[e.Key] = Call(Monsters, "Packed", backDeaths[e.Key]);
        Check(name + ": second write identical", Ser(MonstersLedger, again) == newText, "");
        Sizes(name, deaths.Count, items, deaths.Count - withDrop, oldForm.Length, newText.Length, "death", packMs, unpackMs);
        Console.WriteLine(string.Format("  {0}: {1} deaths carry a drop", name, withDrop));
        if (writeTo != null)
            File.WriteAllText(writeTo, newText, new UTF8Encoding(false));
    }

    // ---- changes and synthetic items ----

    // Partly looted: every 5th list emptied, every 3rd item of the others taken.
    static object Loot(object list, int index)
    {
        Array a = (Array)list;
        if (a == null)
            return null;
        if (index % 5 == 0)
            return Array.CreateInstance(Item, 0);
        List<object> kept = new List<object>();
        for (int i = 0; i < a.Length; i++)
            if (i % 3 != 1)
                kept.Add(a.GetValue(i));
        Array result = Array.CreateInstance(Item, kept.Count);
        for (int i = 0; i < kept.Count; i++)
            result.SetValue(kept[i], i);
        return result;
    }

    static Array Synthetic()
    {
        Array items = Array.CreateInstance(Item, 4);
        // 0: every field set, extremes.
        object a = Activator.CreateInstance(Item);
        Set(a, "uid", (ulong)long.MaxValue); Set(a, "shortName", "Ünïcødé \"quoted\" %s \\ name"); Set(a, "nativeMaterialValue", int.MinValue);
        Set(a, "dyeColor", 3); Set(a, "weightInKg", -0f); Set(a, "drawOrder", int.MaxValue); Set(a, "value1", -1); Set(a, "value2", 1 << 30);
        Set(a, "hits1", -7); Set(a, "hits2", 0x7fff); Set(a, "hits3", 1); Set(a, "stackCount", 999999); Set(a, "enchantmentPoints", -100);
        Set(a, "message", 123456789); Set(a, "legacyMagic", new[] { -1, 0, int.MaxValue, int.MinValue });
        Array magic = Array.CreateInstance(Item.GetField("customMagic").FieldType.GetElementType(), 2);
        object ench = Activator.CreateInstance(magic.GetType().GetElementType());
        Set(ench, "EffectKey", "Doomerfall-Fire"); Set(ench, "CustomParam", "pa,ram\n");
        magic.SetValue(ench, 0);
        Set(a, "customMagic", magic);
        Set(a, "playerTextureArchive", 250); Set(a, "playerTextureRecord", -2); Set(a, "worldTextureArchive", 207); Set(a, "worldTextureRecord", 99);
        Set(a, "itemGroup", 24); Set(a, "groupIndex", 3); Set(a, "currentVariant", 2); Set(a, "isQuestItem", true); Set(a, "questUID", 1UL << 62);
        object symbol = Activator.CreateInstance(Item.GetField("questItemSymbol").FieldType, true);
        Set(symbol, "original", "_item_"); Set(symbol, "name", "item");
        Set(a, "questItemSymbol", symbol);
        Set(a, "trappedSoulType", 5); Set(a, "className", "DaggerfallWorkshop.Game.Doomerfall.DoomerfallAmmo"); Set(a, "poisonType", 0);
        Set(a, "potionRecipe", -555); object repair = Activator.CreateInstance(Item.GetField("repairData").FieldType);
        Set(repair, "sceneName", "DaggerfallBlock"); Set(repair, "timeStarted", (ulong)long.MaxValue); Set(repair, "repairTime", -3);
        Set(a, "repairData", repair); Set(a, "timeForItemToDisappear", uint.MaxValue); Set(a, "timeHealthLeechLastUsed", 1u); Set(a, "artifactIndexBitfield", -1);
        items.SetValue(a, 0);
        // 1: nothing set at all (a new ItemData_v1).
        items.SetValue(Activator.CreateInstance(Item), 1);
        // 2: empty strings and arrays (not null), NaN weight.
        object c = Activator.CreateInstance(Item);
        Set(c, "shortName", ""); Set(c, "className", ""); Set(c, "legacyMagic", new int[0]); Set(c, "weightInKg", float.NaN);
        Set(c, "customMagic", Array.CreateInstance(magic.GetType().GetElementType(), 0));
        items.SetValue(c, 2);
        // 3: tiny float and a poison of None set explicitly (the default).
        object d = Activator.CreateInstance(Item);
        Set(d, "weightInKg", float.Epsilon); Set(d, "poisonType", -1); Set(d, "shortName", "Arrow"); Set(d, "stackCount", 40);
        items.SetValue(d, 3);
        return items;
    }

    static void BadInput()
    {
        foreach (string bad in new[] { "x", "b!!!!", "bAg==", "bAQ==" })
        {
            bool threw = false;
            try { Call(Codec, "Unpack", bad); }
            catch (TargetInvocationException e) { threw = e.InnerException is FormatException; }
            Check("bad text '" + bad + "' is refused with FormatException", threw, "");
        }
        Action<string> log = s => Console.WriteLine("  game log: " + s);
        Dictionary<string, string> unreadable = new Dictionary<string, string>();
        object data = Call(Items, "Unpacked", "{\"$version\":\"v1\",\"packed\":{\"D1|bad\":\"bAQ==\",\"D2|ok\":\"\"},\"stocked\":{}}", unreadable, log);
        Check("unreadable pile record kept for the next save", unreadable.ContainsKey("D1|bad") && ((IDictionary)Get(data, "piles")).Contains("D2|ok"), "");
        string written = Ser(ItemsLedger, Call(Items, "Packed", data, unreadable));
        Check("unreadable pile record written back unchanged", written.Contains("\"D1|bad\":\"bAQ==\""), written);
    }

    // ---- helpers ----

    static void Sizes(string name, int records, int items, int empty, int before, int after, string what, long packMs, long unpackMs)
    {
        Console.WriteLine(string.Format("  {0}: {1} {2}s ({3} empty), {4} items; file {5:N0} -> {6:N0} bytes ({7:0.0}%); per {2} {8:N0} -> {9:N0} bytes; per item {10:N0} -> {11:N0}; pack {12} ms, unpack {13} ms",
            name, records, what, empty, items, before, after, 100.0 * after / Math.Max(1, before), before / Math.Max(1, records), after / Math.Max(1, records),
            before / Math.Max(1, items), after / Math.Max(1, items), packMs, unpackMs));
    }

    static void Check(string what, bool ok, string detail)
    {
        checks++;
        if (!ok)
        {
            fails++;
            Console.WriteLine("FAIL " + what + (detail.Length > 0 ? ": " + detail : ""));
        }
        else
            Console.WriteLine("ok   " + what);
    }

    // Field by field, floats by their bits, nested objects through their own fields (private ones too).
    static bool Same(object a, object b)
    {
        if (a == null || b == null)
            return a == null && b == null;
        Type t = a.GetType();
        if (t != b.GetType())
            return false;
        if (t == typeof(float))
            return BitConverter.SingleToInt32Bits((float)a) == BitConverter.SingleToInt32Bits((float)b);
        if (t.IsPrimitive || t.IsEnum || t == typeof(string))
            return a.Equals(b);
        if (t.IsArray)
        {
            Array x = (Array)a, y = (Array)b;
            if (x.Length != y.Length)
                return false;
            for (int i = 0; i < x.Length; i++)
                if (!Same(x.GetValue(i), y.GetValue(i)))
                    return false;
            return true;
        }
        foreach (FieldInfo f in t.GetFields(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance))
            if (!Same(f.GetValue(a), f.GetValue(b)))
                return false;
        return true;
    }

    static object Call(Type type, string method, params object[] args)
    {
        return type.GetMethod(method, Any).Invoke(null, args);
    }

    static object Get(object o, string field) { return o.GetType().GetField(field, Any).GetValue(o); }

    static void Set(object o, string field, object value)
    {
        FieldInfo f = o.GetType().GetField(field, Any);
        if (value != null && f.FieldType.IsEnum)
            value = Enum.ToObject(f.FieldType, value);
        f.SetValue(o, value);
    }

    static string Ser(Type type, object value)
    {
        return (string)SaveLoad.GetMethod("Serialize", new[] { typeof(Type), typeof(object), typeof(bool) }).Invoke(null, new[] { type, value, (object)false });
    }

    static object Deser(Type type, string text)
    {
        return SaveLoad.GetMethod("Deserialize", new[] { typeof(Type), typeof(string) }).Invoke(null, new object[] { type, text });
    }
}
