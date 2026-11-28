// Doomerfall test only: the weapon mod pack part of the shop-lots survey (-dfshoplotstest, DoomerfallShopLotsTest).
// Restocks many shops of every type over a simulated clock and logs: mod packs per Doom gun against the 1/25 target,
// exotic (rare) packs against 1/3 of basic ones, no mod pack at a shop type that never stocks guns, mod packs only in
// "mods" lots (on top of the delivery), their price and weight, none with guns off, the same lots on a second run, and
// how mod kinds recur within a shop.

using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Items;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallWeaponModsSurvey
    {
        const int Buildings = 60, OtherBuildings = 10, Days = 120, Level = 18, Quality = 20;
        static readonly DFLocation.BuildingTypes[] GunShops = { DFLocation.BuildingTypes.WeaponSmith, DFLocation.BuildingTypes.Armorer, DFLocation.BuildingTypes.GeneralStore, DFLocation.BuildingTypes.PawnShop };
        static readonly DFLocation.BuildingTypes[] OtherShops = { DFLocation.BuildingTypes.Alchemist, DFLocation.BuildingTypes.GemStore, DFLocation.BuildingTypes.ClothingStore, DFLocation.BuildingTypes.Bookseller };

        sealed class Tally
        {
            public int guns, basic, exotic, misplaced, badPrice, otherShopMods;
            public double expected;   // sum over stocked guns of the shop's per-gun mod chance
            public readonly Dictionary<long, List<string>> byShop = new Dictionary<long, List<string>>();
            public readonly StringBuilder sig = new StringBuilder();
        }

        internal static void Run(Action<string> log, int day0)
        {
            if (!DoomerfallWeaponMods.Available)
            {
                log("FAIL weapon mods: the survey's gun set is not DRLA");
                return;
            }
            // b and b2: the first tenth of the shops twice, for the same-lots check (each shop day takes ~1 s to simulate).
            Tally a = Survey(day0, 0), b = Survey(day0, 45), b2 = Survey(day0, 45);
            int mods = a.basic + a.exotic;
            double ratio = (double)mods / Math.Max(1, a.guns), target = DoomerfallWeaponMods.PerGun;
            log(string.Format("{0} weapon mods: {1} mod packs for {2} Doom guns stocked at {3} gun-selling shops over {4} days: {5:F4} per gun (target {6:F4} = 1/25; this sample's shop leans give {7:F4})",
                // Within 25% of what this sample's shop leans give, and those within 35% of 1/25 (60 shops a type: the
                // tinkerer count itself varies).
                Math.Abs(ratio / Math.Max(1e-9, a.expected / Math.Max(1, a.guns)) - 1) < 0.25 && Math.Abs(a.expected / Math.Max(1, a.guns) / target - 1) < 0.35 ? "PASS" : "FAIL", mods, a.guns, GunShops.Length * Buildings, Days, ratio, target, a.expected / Math.Max(1, a.guns)));
            double rare = (double)a.exotic / Math.Max(1, a.basic);
            log(string.Format("{0} weapon mods: {1} rare (exotic) and {2} non-rare (basic) packs: rare at {3:F2} the rate of non-rare (target 0.33)",
                rare > 0.22 && rare < 0.45 ? "PASS" : "FAIL", a.exotic, a.basic, rare));
            log(string.Format("{0} weapon mods: {1} mod packs at {2} shops of types that never stock Doom guns ({3})",
                a.otherShopMods == 0 ? "PASS" : "FAIL", a.otherShopMods, OtherShops.Length * OtherBuildings, string.Join(", ", OtherShops.Select(t => t.ToString()).ToArray())));
            log(string.Format("{0} weapon mods: {1} mod packs outside a mods lot; {2} with the wrong price or weight (basic {3}, exotic {4}, {5} kg)",
                a.misplaced == 0 && a.badPrice == 0 ? "PASS" : "FAIL", a.misplaced, a.badPrice, DoomerfallWeaponMods.BasicPrice, DoomerfallWeaponMods.ExoticPrice, DoomerfallWeaponMods.WeightKg));
            log(b.sig.ToString() == b2.sig.ToString() && b.sig.Length > 0 && a.sig.ToString().StartsWith(b.sig.ToString().Split(';')[0])
                ? "PASS weapon mods: two runs stock the same mod packs on the same days (" + b.sig.Length + " chars)" : "FAIL weapon mods: two runs differ (or the subset stocked none)");

            // Kinds recur within a shop: among shops with 3+ packs, how often the shop's most common kind turns up, against
            // 1/4 (any of four kinds of a rarity, evenly) for a shop with no suppliers' favourites.
            List<List<string>> busy = a.byShop.Values.Where(l => l.Count >= 3).ToList();
            double top = busy.Count == 0 ? 0 : busy.Average(l => (double)l.GroupBy(k => k).Max(g => g.Count()) / l.Count);
            int tinkers = a.byShop.Count(kv => DoomerfallWeaponMods.Lean((int)(kv.Key >> 20), (int)(kv.Key & 0xFFFFF)) > 1);
            log(string.Format("weapon mods: {0} shops stocked a mod pack ({1} of them tinkerers' shops, lean x{2}); in the {3} with 3+ packs the most common kind is {4:P0} of them on average",
                a.byShop.Count, tinkers, DoomerfallWeaponMods.TinkerLean, busy.Count, top));
            log("weapon mods: per kind " + string.Join(", ", a.byShop.Values.SelectMany(l => l).GroupBy(k => k).OrderByDescending(g => g.Count()).Select(g => g.Key + " " + g.Count()).ToArray()));

            DaggerfallConnect.DoomerfallClassCards.GunsMode = false;
            Tally off;
            try { off = Survey(day0, 45); }
            finally { DaggerfallConnect.DoomerfallClassCards.GunsMode = true; }
            log(string.Format("{0} weapon mods with guns off: {1} mod packs and {2} Doom guns stocked", off.basic + off.exotic == 0 ? "PASS" : "FAIL", off.basic + off.exotic, off.guns));
        }

        static Tally Survey(int day0, int fewer)
        {
            Tally t = new Tally();
            long shop = 0;
            DFLocation.BuildingTypes type = DFLocation.BuildingTypes.WeaponSmith;
            float chance = 0;
            DoomerfallShopLots.Observer = lot =>
            {
                foreach (DoomerfallDoomItem d in lot.items.OfType<DoomerfallDoomItem>())
                {
                    if (d.IsGun) { t.guns++; t.expected += chance; continue; }
                    if (!DoomerfallWeaponMods.Is(d.DoomClass)) continue;
                    bool exotic = DoomerfallWeaponMods.IsExotic(d.DoomClass);
                    if (exotic) t.exotic++; else t.basic++;
                    if (lot.template != "mods") t.misplaced++;
                    if (d.value != (exotic ? DoomerfallWeaponMods.ExoticPrice : DoomerfallWeaponMods.BasicPrice) || Math.Abs(d.weightInKg - DoomerfallWeaponMods.WeightKg) > 0.001f) t.badPrice++;
                    if (Array.IndexOf(OtherShops, type) >= 0) t.otherShopMods++;
                    List<string> kinds;
                    if (!t.byShop.TryGetValue(shop, out kinds)) t.byShop[shop] = kinds = new List<string>();
                    kinds.Add(d.DoomClass);
                    t.sig.Append(shop).Append(':').Append(lot.day).Append(':').Append(d.DoomClass).Append(';');
                }
            };
            try
            {
                foreach (DFLocation.BuildingTypes each in GunShops.Concat(OtherShops))
                {
                    type = each;
                    int count = Array.IndexOf(GunShops, each) >= 0 ? Buildings : OtherBuildings;
                    for (int b = 0; b < Math.Max(1, count - fewer * count / 50); b++)
                    {
                        int location = 50000 + (int)each * 1000 + b, key = 11 + b;
                        shop = ((long)location << 20) | (uint)key;
                        chance = DoomerfallWeaponMods.PerGun * DoomerfallWeaponMods.Lean(location, key);
                        DaggerfallLoot shelf = new GameObject("Doomerfall weapon mods test shelf").AddComponent<DaggerfallLoot>();
                        PlayerGPS.DiscoveredBuilding building = new PlayerGPS.DiscoveredBuilding { buildingType = each, quality = Quality, buildingKey = key };
                        DoomerfallShopLots.Place place = new DoomerfallShopLots.Place { region = "Daggerfall", village = b % 3 == 0 };
                        using (new WorldLevel.Scope(Level))
                            for (int d = 1; d <= Days; d++)
                                DoomerfallShopLedger.Restock(shelf, building, location, 0, 1, day0 + d, Level, place);
                        UnityEngine.Object.Destroy(shelf.gameObject);
                    }
                }
            }
            finally { DoomerfallShopLots.Observer = null; }
            return t;
        }
    }
}
