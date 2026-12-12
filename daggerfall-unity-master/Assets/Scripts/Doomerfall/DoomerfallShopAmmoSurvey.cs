// Doomerfall test only (-dfshopammosurvey <dir>): the seeded shop ammo survey for storeammo 02, then quits. Needs no
// bridge session. Reads real towns' shops (type, quality, building key) from Daggerfall's location data and lists each
// one's fixed ammo plan (DoomerfallShopLots.AmmoPlan, the plan the shelves are topped up to) into <dir>/survey.txt:
// every shop of a few named towns, then totals by shop type and quality band over every shop in the sample regions,
// and PASS/FAIL lines for the card's rules.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallShopAmmoSurvey : MonoBehaviour
    {
        static readonly string[][] Towns =
        {
            new[] { "Daggerfall", "Daggerfall" }, new[] { "Sentinel", "Sentinel" }, new[] { "Wayrest", "Wayrest" },
            new[] { "Daggerfall", "Gothway Garden" }, new[] { "Orsinium Area", "Orsinium" },
        };
        static readonly string[] Regions = { "Daggerfall", "Sentinel", "Wayrest", "Orsinium Area", "Alik'r Desert" };
        static readonly string[] Inappropriate = { "PawnShop", "Alchemist", "Bookseller", "ClothingStore", "GemStore", "FurnitureStore" };

        string dir;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfshopammosurvey");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallShopAmmoSurvey");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallShopAmmoSurvey>().dir = args[at + 1];
        }

        IEnumerator Start()
        {
            float giveUp = Time.realtimeSinceStartup + 60;
            while ((DaggerfallUnity.Instance == null || !DaggerfallUnity.Instance.IsReady || string.IsNullOrEmpty(DaggerfallUnity.Instance.Arena2Path)
                || QuestMachine.Instance == null) && Time.realtimeSinceStartup < giveUp)
                yield return null;
            yield return null;
            Directory.CreateDirectory(dir);
            StringBuilder report = new StringBuilder();
            try { Run(report); }
            catch (Exception e) { report.AppendLine("error " + e); }
            File.WriteAllText(Path.Combine(dir, "survey.txt"), report.ToString());
            Application.Quit();
        }

        sealed class Shop
        {
            public string town, type;
            public int quality;
            public List<DoomerfallShopAmmo.Stock> plan;
        }

        // A stack's daily amount in rounds, and the same in bullets (rounds / the type's scale).
        static int Rounds(DoomerfallShopAmmo.Stock s) { return DoomerfallShopAmmo.Round(s.type, s.rounds); }
        static float Bullets(DoomerfallShopAmmo.Stock s) { return Rounds(s) / DoomerfallShopAmmo.Scale[s.type]; }
        static bool Rare(int tier) { return DoomerfallAmmoTiers.Tiers[tier].priceMul >= 28; }   // Adamantium and dearer

        void Run(StringBuilder report)
        {
            ContentReader reader = DaggerfallUnity.Instance.ContentReader;
            report.AppendLine("Shop ammo survey (storeammo 02). Amounts are one day's restock before its +-10% variation.");
            report.AppendLine("Format: <stack> <rounds> (<bullet-equivalent>) [lot]; * marks a specialty.");
            foreach (string[] t in Towns)
            {
                DFLocation location;
                if (!reader.GetLocation(t[0], t[1], out location)) { report.AppendFormat("\n{0} / {1}: not found\n", t[0], t[1]); continue; }
                report.AppendFormat("\n== {0} / {1} (map {2}) ==\n", t[0], t[1], location.MapTableData.MapId);
                foreach (Shop s in Shops(location).OrderBy(x => x.type).ThenBy(x => x.quality))
                {
                    report.AppendFormat("  {0,-14} q{1,-2} {2} stacks, {3:0} bullets-eq:", s.type, s.quality, s.plan.Count, s.plan.Sum(Bullets));
                    foreach (DoomerfallShopAmmo.Stock st in s.plan)
                        report.AppendFormat(" [{0}{1} {2} ({3:0}) {4}]", st.special ? "*" : "", DoomerfallAmmoTiers.Name(st.type, st.tier), Rounds(st), Bullets(st), st.lot);
                    report.AppendLine();
                }
            }

            List<Shop> all = new List<Shop>();
            foreach (string region in Regions)
            {
                int index = reader.MapFileReader.GetRegionIndex(region);
                if (index < 0) continue;
                DFRegion r = reader.MapFileReader.GetRegion(index);
                for (int i = 0; i < r.LocationCount; i++)
                {
                    DFLocation location;
                    if (reader.GetLocation(index, i, out location) && location.Loaded && location.Exterior.ExteriorData.Width > 0)
                    {
                        try { all.AddRange(Shops(location)); }
                        catch (Exception e) { report.AppendFormat("skipped {0}: {1}\n", location.Name, e.Message); }
                    }
                }
            }
            report.AppendFormat("\n== Totals over {0} shops in {1} ==\n", all.Count, string.Join(", ", Regions));
            foreach (var group in all.GroupBy(s => s.type).OrderBy(g => g.Key))
            {
                Totals(report, group.Key + " all", group.ToList());
                foreach (int[] band in new[] { new[] { 1, 7 }, new[] { 8, 14 }, new[] { 15, 20 } })
                    Totals(report, string.Format("{0} q{1}-{2}", group.Key, band[0], band[1]), group.Where(s => s.quality >= band[0] && s.quality <= band[1]).ToList());
            }
            Checks(report, all);
        }

        void Totals(StringBuilder report, string label, List<Shop> shops)
        {
            if (shops.Count == 0) return;
            List<DoomerfallShopAmmo.Stock> stacks = shops.SelectMany(s => s.plan).ToList();
            List<DoomerfallShopAmmo.Stock> normal = stacks.Where(s => !s.special).ToList(), special = stacks.Where(s => s.special).ToList();
            List<DoomerfallShopAmmo.Stock> tiered = stacks.Where(s => s.tier != DoomerfallAmmoTiers.Regular).ToList();
            int regularOnly = shops.Count(s => s.plan.All(x => x.tier == DoomerfallAmmoTiers.Regular));
            int rareOnly = shops.Count(s => s.plan.All(x => x.tier != DoomerfallAmmoTiers.Regular));
            List<float> sp = special.Select(Bullets).OrderBy(x => x).ToList();
            report.AppendFormat("  {0,-22} {1,5} shops: stacks/shop {2:0.0}, bullets-eq/shop {3:0}, gold value/shop {4:0}; non-specialty stack mean {5:0} (min {6:0} max {7:0}); " +
                "specialty in {8:0}% of shops, amount min {9:0} median {10:0} max {11:0}; Regular stacks {12:0}% of stacks; shops with no Regular {13:0}%, only Regular {14:0}%; rare tiers (Adamantium+) {15:0}% of tiered stacks\n",
                label, shops.Count, (double)stacks.Count / shops.Count, shops.Sum(s => s.plan.Sum(Bullets)) / shops.Count,
                shops.Sum(s => s.plan.Sum(x => Rounds(x) * DoomerfallAmmoTiers.Price(x.type, x.tier))) / (double)shops.Count,
                normal.Count > 0 ? normal.Average(Bullets) : 0, normal.Count > 0 ? normal.Min(Bullets) : 0, normal.Count > 0 ? normal.Max(Bullets) : 0,
                100.0 * shops.Count(s => s.plan.Any(x => x.special)) / shops.Count, sp.Count > 0 ? sp[0] : 0, sp.Count > 0 ? sp[sp.Count / 2] : 0, sp.Count > 0 ? sp[sp.Count - 1] : 0,
                stacks.Count > 0 ? 100.0 * stacks.Count(s => s.tier == DoomerfallAmmoTiers.Regular) / stacks.Count : 0,
                100.0 * rareOnly / shops.Count, 100.0 * regularOnly / shops.Count,
                tiered.Count > 0 ? 100.0 * tiered.Count(s => Rare(s.tier)) / tiered.Count : 0);
        }

        static void Check(StringBuilder report, bool pass, string text) { report.AppendLine((pass ? "PASS " : "FAIL ") + text); }

        // One Doom pickup of slack for rounding (a cell pickup is 20 rounds).
        static float Slack(DoomerfallShopAmmo.Stock s) { return new[] { 10, 4, 1, 20 }[s.type] / DoomerfallShopAmmo.Scale[s.type]; }

        void Checks(StringBuilder report, List<Shop> all)
        {
            report.AppendLine("\n== Checks ==");
            List<Shop> smiths = all.Where(s => s.type == "WeaponSmith").ToList(), stores = all.Where(s => s.type == "GeneralStore").ToList();
            List<Shop> armorers = all.Where(s => s.type == "Armorer").ToList(), odd = all.Where(s => Inappropriate.Contains(s.type)).ToList();
            Func<Shop, int> regularKinds = s => s.plan.Count(x => x.tier == DoomerfallAmmoTiers.Regular);
            Check(report, smiths.Count > 0 && smiths.All(s => regularKinds(s) >= 2), string.Format("every weapon smith has at least 2 basic (Regular) kinds ({0} smiths, fewest {1})", smiths.Count, smiths.Count > 0 ? smiths.Min(regularKinds) : 0));
            List<DoomerfallShopAmmo.Stock> storeBasic = stores.SelectMany(s => s.plan).Where(x => x.tier == DoomerfallAmmoTiers.Regular && !x.special).ToList();
            float storeMean = storeBasic.Count > 0 ? storeBasic.Average(Bullets) : 0;
            Check(report, storeMean >= 170 && storeMean <= 230, string.Format("general store basic stacks average about 200 bullets-eq ({0:0})", storeMean));
            // Basic ammo: Regular and the cheap tiers (Steel, Silver: 5x and 7x the base price).
            Func<List<Shop>, double> regularShare = list => { var st = list.SelectMany(s => s.plan).ToList(); return st.Count == 0 ? 0 : (double)st.Count(x => DoomerfallAmmoTiers.Tiers[x.tier].priceMul <= 7) / st.Count; };
            Check(report, regularShare(stores) > 2 * regularShare(smiths) && regularShare(stores) > 2 * regularShare(armorers),
                string.Format("general stores far more basic than weapon smiths and armourers (Regular, Steel and Silver share of stacks {0:0%} vs {1:0%} and {2:0%})", regularShare(stores), regularShare(smiths), regularShare(armorers)));
            double before = all.Sum(s => OldBullets(s.type, s.quality)), after = all.Sum(s => s.plan.Sum(Bullets));
            Check(report, after > 1.25 * before, string.Format("significantly more ammo overall: {0:0} bullets-eq on all surveyed shelves, against {1:0} from storeammo 01's rules ({2:+0%;-0%})", after, before, after / before - 1));
            double armorerRareOnly = armorers.Count == 0 ? 0 : (double)armorers.Count(s => regularKinds(s) == 0) / armorers.Count;
            Check(report, armorerRareOnly > 0.5, string.Format("most armourers carry only tiered ammo ({0:0%})", armorerRareOnly));
            List<DoomerfallShopAmmo.Stock> specials = smiths.Concat(armorers).SelectMany(s => s.plan).Where(x => x.special).ToList();
            Check(report, specials.Count > 0 && specials.All(x => Bullets(x) >= 300 - Slack(x) && Bullets(x) <= 2000 + Slack(x)),
                string.Format("ammo shop specialties are 300-2000 bullets-eq ({0} specialties, {1:0}-{2:0})", specials.Count, specials.Count > 0 ? specials.Min(Bullets) : 0, specials.Count > 0 ? specials.Max(Bullets) : 0));
            double smithSpecial = smiths.Count == 0 ? 0 : (double)smiths.Count(s => s.plan.Any(x => x.special)) / smiths.Count;
            Check(report, smithSpecial > 0.7, string.Format("most weapon smiths have a big specialty stock ({0:0%})", smithSpecial));
            List<DoomerfallShopAmmo.Stock> grabs = odd.SelectMany(s => s.plan).ToList();
            Check(report, odd.Count > 0 && odd.All(s => s.plan.Count > 0) && grabs.All(x => Bullets(x) >= 30 - Slack(x) && Bullets(x) <= 50 + Slack(x)),
                string.Format("every other shop has a small grab bag of 30-50 bullets-eq a stack, within one pickup ({0} shops, {1} stacks, {2:0}-{3:0}, {4} tiers seen)", odd.Count, grabs.Count,
                    grabs.Count > 0 ? grabs.Min(Bullets) : 0, grabs.Count > 0 ? grabs.Max(Bullets) : 0, grabs.Select(x => x.tier).Distinct().Count()));
            foreach (List<Shop> list in new[] { smiths, armorers, stores })
            {
                if (list.Count == 0) continue;
                List<Shop> low = list.Where(s => s.quality <= 7).ToList(), high = list.Where(s => s.quality >= 15).ToList();
                if (low.Count == 0 || high.Count == 0) continue;
                double lowAmount = low.Average(s => s.plan.Sum(Bullets)), highAmount = high.Average(s => s.plan.Sum(Bullets));
                Func<List<Shop>, double> price = l => { var st = l.SelectMany(s => s.plan).Where(x => x.tier != DoomerfallAmmoTiers.Regular).ToList(); return st.Count == 0 ? 0 : st.Average(x => DoomerfallAmmoTiers.Tiers[x.tier].priceMul); };
                Check(report, highAmount > lowAmount && (list == stores || price(high) > price(low)),
                    string.Format("{0}: quality 15-20 holds more ({1:0} vs {2:0} bullets-eq at quality 1-7) and dearer tiers (mean price multiple {3:0.0} vs {4:0.0})",
                        list[0].type, highAmount, lowAmount, price(high), price(low)));
            }
        }

        // What storeammo 01 stocked on average, in bullets-eq, for the comparison: Regular 300 a kind (1,200) at general
        // stores and weapon smiths, half at armourers, times 0.7-1.3 by quality; weapon smiths also rolled each higher
        // tier per kind with its old chance x (0.5 + quality/20), capped at 95%, in 1-2 packs (80 bullets, 20 shells,
        // 8 rockets, 100 cells: 310 bullets-eq for the four kinds). Other shops had none.
        static readonly int[] OldSmithChance = { 0, 50, 45, 35, 35, 12, 6, 25, 25, 10 };
        static double OldBullets(string type, int quality)
        {
            double sells = type == "GeneralStore" || type == "WeaponSmith" ? 1 : type == "Armorer" ? 0.5 : 0;
            int q = Mathf.Clamp(quality, 1, 20);
            double total = 1200 * sells * (0.7 + 0.6 * (q - 1) / 19.0);
            if (type == "WeaponSmith")
                for (int k = 1; k < OldSmithChance.Length; k++)
                    total += Math.Min(95, Mathf.RoundToInt(OldSmithChance[k] * (0.5f + q / 20f))) / 100.0 * 1.5 * 310;
            return total;
        }

        static IEnumerable<Shop> Shops(DFLocation location)
        {
            DFBlock[] blocks = RMBLayout.GetLocationBuildingData(location);
            int width = location.Exterior.ExteriorData.Width, height = location.Exterior.ExteriorData.Height;
            for (int y = 0; y < height; y++)
                for (int x = 0; x < width; x++)
                {
                    BuildingSummary[] buildings = RMBLayout.GetBuildingData(blocks[y * width + x], x, y);
                    if (buildings == null) continue;
                    foreach (BuildingSummary b in buildings)
                    {
                        if (!RMBLayout.IsShop(b.BuildingType)) continue;
                        PlayerGPS.DiscoveredBuilding d = new PlayerGPS.DiscoveredBuilding { buildingType = b.BuildingType, quality = b.Quality, buildingKey = b.buildingKey };
                        yield return new Shop { town = location.Name, type = b.BuildingType.ToString(), quality = b.Quality,
                            plan = DoomerfallShopLots.AmmoPlan(d, (int)location.MapTableData.MapId, location.RegionName) };
                    }
                }
        }
    }
}
