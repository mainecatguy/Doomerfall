// Doomerfall: which Doom ammo a shop carries and how much (storeammo 02, owner 2026-12-10). The shop lot system
// (DoomerfallShopLots.StockAmmo) owns the data, an "ammo" record per shop type in Resources/Doomerfall/ShopLots.txt, and
// puts the stock on the shelf as ammo lots; this file is the arithmetic.
//
// Each shop has a fixed ammo plan from its own seed (town and building, gamedesign.md Randomness), never adapting to the
// player: a basic lot (Regular ammo of a few kinds), material-themed lots (one tier, a few kinds: "a Dwemer-themed lot"),
// a grab bag (a few odd stacks of any kind and tier), and specialties (one kind in one lot carried in a big stock).
// Amounts are in bullets and scaled per type by Doom's pickup ratio (Scale). Shop quality raises both the amounts and the
// odds of the rarer tiers. Each daily restock varies a little around the plan's amounts.

using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallShopAmmo
    {
        /// <summary>One stack of a shop's plan: an ammo type and tier, its amount in rounds, the lot it comes in.</summary>
        internal sealed class Stock
        {
            public int type, tier;
            public float rounds;
            public string lot;
            public bool special;
        }

        // Bullets to each type (bullets, shells, rockets, cells): Doom's pickup ratio as storeammo 01 set it with the owner
        // ("300 of bullets and energy cells and proportionally less of shotgun shells and rockets"): a clip is 10 bullets,
        // shells come 4 at a time, a rocket 1 at a time.
        internal static readonly float[] Scale = { 1f, 0.4f, 0.1f, 1f };

        // Doom's small pickup per type. Stock is a whole number of these, at least one.
        static readonly int[] Unit = { 10, 4, 1, 20 };

        const int Kinds = 4;

        /// <summary>
        /// The shop's fixed plan. rule is the shop type's "ammo" record, tierWeights the base weight of each tier
        /// (DoomerfallAmmoTiers order) before the quality tilt. Same inputs, same plan.
        /// </summary>
        internal static List<Stock> Plan(DoomerfallShopLots.Rec rule, float[] tierWeights, int quality, int mapID, int buildingKey)
        {
            List<Stock> plan = new List<Stock>();
            if (rule == null)
                return plan;
            System.Random rng = new System.Random((int)(Seed(mapID, buildingKey) & 0x7fffffff));
            float q01 = (Mathf.Clamp(quality, 1, 20) - 1) / 19f;
            // Better shops hold more: about 0.8x at quality 1 to 1.2x at quality 20.
            float size = 0.8f + 0.4f * q01;
            float[] weights = Tilt(tierWeights, quality);

            // Basic lot: Regular ammo of a few kinds.
            if (rng.Next(100) < rule.Int("basic_chance", 100))
            {
                int[] kinds = Kinds_(rng, Range(rng, rule.Get("basic", "0")));
                foreach (int k in kinds)
                    plan.Add(new Stock { type = k, tier = DoomerfallAmmoTiers.Regular, lot = "basic", rounds = rule.Int("basic_amount", 200) * size * Jitter(rng) });
            }

            // Material-themed lots: each one tier, a few kinds. A shop never has two lots of one tier.
            bool[] allowed = Allowed(rule.List("theme_tiers"));
            for (int i = Range(rng, rule.Get("themes", "0")); i > 0; i--)
            {
                int tier = PickTier(rng, weights, allowed);
                if (tier < 0)
                    break;
                allowed[tier] = false;
                foreach (int k in Kinds_(rng, Range(rng, rule.Get("theme_kinds", "1"))))
                    plan.Add(new Stock { type = k, tier = tier, lot = DoomerfallAmmoTiers.Tiers[tier].name, rounds = rule.Int("theme_amount", 200) * size * Jitter(rng) });
            }

            // Specialties: one kind in one lot carried in a big stock (the theme lots first, where the rule says so).
            int specials = rng.Next(100) < rule.Int("special", 0) ? 1 : 0;
            while (specials > 0 && specials < 3 && rng.Next(100) < rule.Int("special_more", 0))
                specials++;
            string where = rule.Get("special_in", "any");
            for (int s = 0; s < specials; s++)
            {
                List<Stock> candidates = plan.FindAll(st => !st.special && (where == "any" || (where == "basic") == (st.lot == "basic")));
                if (candidates.Count == 0)
                    candidates = plan.FindAll(st => !st.special);
                if (candidates.Count == 0)
                    break;
                Stock chosen = candidates[rng.Next(candidates.Count)];
                chosen.special = true;
                chosen.rounds = Special(rng, rule.Get("special_amount", "300-2000"), q01);
            }

            // Grab bag: a few odd stacks of any kind and tier, small amounts. Quality leans toward the top of the range.
            bool[] any = Allowed(rule.List("grab_tiers"));
            int lo, hi;
            Bounds(rule.Get("grab_amount", "30-50"), out lo, out hi);
            for (int i = Range(rng, rule.Get("grab", "0")); i > 0; i--)
            {
                int type = rng.Next(Kinds), tier = PickTier(rng, weights, any);
                if (tier < 0 || plan.Exists(st => st.type == type && st.tier == tier))
                    continue;
                plan.Add(new Stock { type = type, tier = tier, lot = "grab bag", rounds = lo + (hi - lo) * ((float)rng.NextDouble() + q01) / 2f });
            }
            return plan;
        }

        /// <summary>A day's amount of one planned stack: the plan's amount, give or take 10%, in whole Doom pickups.</summary>
        internal static int Restock(Stock stock)
        {
            return Round(stock.type, stock.rounds * UnityEngine.Random.Range(0.9f, 1.1f));
        }

        /// <summary>The most one day's restock can bring of a planned stack.</summary>
        internal static int DayMax(Stock stock)
        {
            return Round(stock.type, stock.rounds * 1.1f);
        }

        /// <summary>Rounds of this type for an amount given in bullets, in whole Doom pickups, at least one.</summary>
        internal static int Round(int type, float bullets)
        {
            return Mathf.Max(1, Mathf.RoundToInt(bullets * Scale[type] / Unit[type])) * Unit[type];
        }

        // A specialty's amount in bullets, from lo to hi, mostly near lo: lo * (hi/lo)^(u^e). Quality lowers e, so a
        // better shop's specialty is bigger: quality 1 has a median near 1.4x lo, quality 20 near 2.6x lo (with lo 300 and
        // hi 2000: about 420 and 775; the extreme 2000 is rare).
        static float Special(System.Random rng, string range, float q01)
        {
            int lo, hi;
            Bounds(range, out lo, out hi);
            float e = 2.5f - 1.5f * q01;
            return lo * Mathf.Pow((float)hi / lo, Mathf.Pow((float)rng.NextDouble(), e));
        }

        // Quality tilts the tier weights toward the rarer, dearer tiers: each tier's weight is multiplied by
        // (quality / 10) ^ (0.6 x rank), rank = log2(price multiple / 5), so Regular and Steel do not move, a quality 10
        // shop keeps the base weights, a quality 1 shop almost never has Daedric and a quality 20 shop has it five times as often.
        internal static float[] Tilt(float[] baseWeights, int quality)
        {
            float[] w = new float[baseWeights.Length];
            float q = Mathf.Clamp(quality, 1, 20) / 10f;
            for (int k = 0; k < w.Length; k++)
            {
                float rank = Mathf.Max(0f, Mathf.Log(DoomerfallAmmoTiers.Tiers[k].priceMul / 5f, 2f));
                w[k] = baseWeights[k] * Mathf.Pow(q, 0.6f * rank);
            }
            return w;
        }

        static int PickTier(System.Random rng, float[] weights, bool[] allowed)
        {
            float total = 0;
            for (int k = 0; k < weights.Length; k++)
                if (allowed[k]) total += weights[k];
            if (total <= 0)
                return -1;
            float x = (float)rng.NextDouble() * total;
            int last = -1;
            for (int k = 0; k < weights.Length; k++)
            {
                if (!allowed[k] || weights[k] <= 0)
                    continue;
                last = k;
                if ((x -= weights[k]) < 0)
                    return k;
            }
            return last;
        }

        // Tiers a list names (by DoomerfallAmmoTiers name); an empty list allows every tier but Regular.
        static bool[] Allowed(string[] names)
        {
            bool[] allowed = new bool[DoomerfallAmmoTiers.Tiers.Length];
            for (int k = 0; k < allowed.Length; k++)
                allowed[k] = names.Length == 0 ? k != DoomerfallAmmoTiers.Regular : Array.IndexOf(names, DoomerfallAmmoTiers.Tiers[k].name) >= 0;
            return allowed;
        }

        // n different ammo kinds, in random order.
        static int[] Kinds_(System.Random rng, int n)
        {
            int[] all = { 0, 1, 2, 3 };
            for (int i = all.Length - 1; i > 0; i--)
            {
                int j = rng.Next(i + 1);
                int t = all[i]; all[i] = all[j]; all[j] = t;
            }
            int[] some = new int[Mathf.Clamp(n, 0, Kinds)];
            Array.Copy(all, some, some.Length);
            return some;
        }

        static float Jitter(System.Random rng) { return 0.9f + 0.2f * (float)rng.NextDouble(); }

        static int Range(System.Random rng, string range)
        {
            int lo, hi;
            Bounds(range, out lo, out hi);
            return lo + rng.Next(hi - lo + 1);
        }

        static void Bounds(string range, out int lo, out int hi)
        {
            int dash = range.IndexOf('-');
            string a = dash < 0 ? range : range.Substring(0, dash), b = dash < 0 ? range : range.Substring(dash + 1);
            int.TryParse(a, NumberStyles.Integer, CultureInfo.InvariantCulture, out lo);
            int.TryParse(b, NumberStyles.Integer, CultureInfo.InvariantCulture, out hi);
            lo = Mathf.Max(0, lo);
            hi = Mathf.Max(lo, hi);
        }

        // A shop's seed from its town and building, mixed so neighbouring keys differ. Separate from other seeds by its salt.
        internal static uint Seed(int mapID, int buildingKey)
        {
            uint h = 0x9E3779B9u ^ 0xA3307u; // Salt: shop ammo.
            h = Mix(h ^ (uint)mapID);
            h = Mix(h ^ (uint)buildingKey);
            return h;
        }

        static uint Mix(uint x)
        {
            x ^= x >> 16; x *= 0x7feb352du;
            x ^= x >> 15; x *= 0x846ca68bu;
            x ^= x >> 16;
            return x;
        }
    }
}
