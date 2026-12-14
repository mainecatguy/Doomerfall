// Doomerfall: ammo material tiers (owner, 2026-11-24, card ammotiers/04). Each tier is a Daggerfall material with
// its own name, damage bonus, price and weight, as multiples of each ammo type's base values. Runs only
// in a bridge session.
//
// A tiered stack is told apart by its template index, which Daggerfall saves and stacks by: Regular keeps the plain
// ammo templates 9101-9104, so old saves load as Regular, and tier k of ammo type t is 9200 + 10t + k.

using System;
using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallAmmoTiers
    {
        internal struct Tier
        {
            public string name;
            public WeaponMaterialTypes material; // The Daggerfall material this tier maps to.
            public double[] bonus;               // Damage bonus as a fraction (0.2 is +20%) for each ammo type, in
                                                 // DoomerfallAmmo.Types order: bullets, shells, rockets, cells.
            public double baseBonus;             // The material's general bonus, before any ammo type's own (Own).
            public int priceMul;                 // Price per round, as a multiple of the base price.
            public float weightMul;
            public Color32 dark, light;          // The material's colour ramp (Daggerfall's metal dye), darkest and lightest.
        }

        internal const int Regular = 0, Daedric = 9;
        internal const int Bullets = 0, Shells = 1, Rockets = 2, Cells = 3, TypeCount = 4; // DoomerfallAmmo.Types order

        // The owner's table, in its order. Prices are multiples of each type's base reference; nothing is 1x, Regular is 3x
        // (owner, 2026-11-27, Q&A item 36). The bonus given here is every ammo type's; a type with its own bonus for a
        // tier is set in Own below (card ammotypes/01). Tint ramps are the darkest and lightest colours of each material's metal dye
        // table (ImageProcessing.GetMetalColorTable) in ART_PAL.COL, the palette of Daggerfall's item pictures.
        internal static readonly Tier[] Tiers =
        {
            T("Regular",    WeaponMaterialTypes.Iron,       0.00,  3, 1.0f,  44,  44,  45, 119, 119, 119),
            T("Steel",      WeaponMaterialTypes.Steel,      0.20,  5, 1.0f,  44,  44,  44, 220, 220, 220),
            T("Silver",     WeaponMaterialTypes.Silver,     0.10,  7, 1.0f,  94,  94, 109, 254, 255, 199),
            T("Moonstone",  WeaponMaterialTypes.Elven,      0.35, 14, 0.5f, 110, 110, 110, 254, 255, 199),
            T("Dwemer",     WeaponMaterialTypes.Dwarven,    0.50, 15, 2.0f,  58,  51,  25, 255, 246, 103),
            T("Adamantium", WeaponMaterialTypes.Adamantium, 0.60, 28, 1.0f,  19,  19,  19,  75,  75,  85),
            T("Orichalcum", WeaponMaterialTypes.Orcish,     0.70, 32, 1.0f,  23,  23,  23,  92, 127,  54),
            T("Mithril",    WeaponMaterialTypes.Mithril,    0.40, 40, 0.1f,  19,  19,  19,  62, 105, 167),
            T("Ebony",      WeaponMaterialTypes.Ebony,      1.00, 45, 2.0f,  19,  19,  19, 119, 119, 119),
            T("Daedric",    WeaponMaterialTypes.Daedric,    1.00, 75, 1.0f,  83,  32,  10, 198,  95,  31),
        };

        static Tier T(string name, WeaponMaterialTypes material, double bonus, int price, float weight,
            byte dr, byte dg, byte db, byte lr, byte lg, byte lb)
        {
            double[] byType = new double[TypeCount];
            for (int t = 0; t < byType.Length; t++)
                byType[t] = bonus;
            return new Tier { name = name, material = material, bonus = byType, baseBonus = bonus, priceMul = price, weightMul = weight,
                dark = new Color32(dr, dg, db, 255), light = new Color32(lr, lg, lb, 255) };
        }

        // Bonuses one ammo type has of its own for a tier, replacing the tier's bonus for that type: { type, tier, bonus }.
        // The shells card (ammotypes/02, owner 2026-12-13) gives each shell that changes what a barrel fires its total
        // damage as its bonus; Doom's effect for it (DoomerfallAmmoShells.zs) only shares that damage out among its slugs,
        // pellets or grains, and Ebony Sand's falls off with distance there. Regular, Silver and Mithril shells keep the
        // table's bonus. The ammo whose effect is on the hit (ammotypes/04, DoomerfallAmmoHits.zs) gets its hit as its bonus;
        // the bleeding, burning, fragments and second enemy come on top in Doom.
        static readonly double[][] Own =
        {
            new double[] { Shells, 1, 0.20 }, // Steel Slugs, 120%
            new double[] { Shells, 3, 0.30 }, // Fine Buckshot (Moonstone), 130%
            new double[] { Shells, 4, 0.35 }, // Dwemer Centurion Slugs, 135%
            new double[] { Shells, 5, 0.20 }, // Adamantium Penetrators, 120%
            new double[] { Shells, 6, 0.00 }, // Orichalcum Razor Buckshot: 100% hit, 100% bleeding
            new double[] { Shells, 8, 3.00 }, // Ebony Sand, 400% up close
            new double[] { Shells, 9, 0.50 }, // Daedric Shells: 150% hit, 150% burn
            // Bullets: Gemini Rounds, Small Gauge and Black Powder deal their damage through Doom's shot (140%, 185% and
            // 340% of a Regular bullet, DoomerfallAmmoBullets.zs), which replaces the tier's bonus (ammotypes bullets card).
            new double[] { Bullets, 3, 0.00 },
            new double[] { Bullets, 6, 0.00 },
            new double[] { Bullets, 8, 0.00 },
            new double[] { Bullets, 4, 0.35 }, // Dwemer Frag Rounds: 135% hit, fragments on top
            new double[] { Bullets, 5, 0.20 }, // Adamantium Bullets: 120% hit, passes into 1 more enemy
            new double[] { Bullets, 9, 0.50 }, // Daedric Bullets: 150% hit, 150% burn, passes into 1 more enemy
        };

        static DoomerfallAmmoTiers()
        {
            foreach (double[] o in Own)
                Tiers[(int)o[1]].bonus[(int)o[0]] = o[2];
        }

        // The damage bonus of one ammo type in one tier, as a fraction (0.5 is +50%).
        internal static double Bonus(int type, int tier) { return Tiers[tier].bonus[type]; }

        // Rounds in one vendor pack. Every tier's pack holds the same as Regular's: higher tiers are rarer, not smaller
        // (owner, 2026-11-26). Shop stock only: pickups and drops in Doom give stock Doom's amounts, which
        // DoomerfallAmmoPickup.Rounds (DoomerfallAmmo.zs) decides and sends here with each take.
        internal static readonly int[] ShopPack = { 80, 20, 8, 100 };

        internal static int Template(int type, int tier)
        {
            return tier == Regular ? DoomerfallAmmo.Types[type].template : 9200 + type * 10 + tier;
        }

        // Splits a template index into its ammo type and tier. False for anything that is not ammo.
        internal static bool FromTemplate(int template, out int type, out int tier)
        {
            type = tier = -1;
            for (int t = 0; t < DoomerfallAmmo.Types.Length; t++)
            {
                if (template == DoomerfallAmmo.Types[t].template) { type = t; tier = Regular; return true; }
                int k = template - (9200 + t * 10);
                if (k > Regular && k < Tiers.Length) { type = t; tier = k; return true; }
            }
            return false;
        }

        // Regular has no material, so it is the plain name ("Bullets"); a tier puts its material first ("Silver Rockets")
        // (owner, 2026-11-26). Shells and bullets have the owner's own names (card ammotypes/07; Moonstone's carry no
        // material, owner 2026-12-13). Doom's pickup tags (DoomerfallAmmo.zs) match. A save holds only the template, so
        // old saves show the new name.
        static readonly string[][] OwnNames =
        {
            new[] { null, "Steel Bullets", "Silver Bullets", "Gemini Rounds", "Dwemer Frag Rounds", "Adamantium Bullets",
                "Orichalcum Small Gauge", "Mithril Bullets", "Ebony Black Powder", "Daedric Bullets" },
            new[] { null, "Steel Slugs", "Silver Shells", "Fine Buckshot", "Dwemer Centurion Slugs", "Adamantium Penetrators",
                "Orichalcum Razor Buckshot", "Mithril Buckshot", "Ebony Sand", "Daedric Shells" },
        };

        internal static string Name(int type, int tier)
        {
            if (type < OwnNames.Length && OwnNames[type][tier] != null)
                return OwnNames[type][tier];
            string name = DoomerfallAmmo.Types[type].name;
            return tier == Regular ? name : Tiers[tier].name + " " + name;
        }
        internal static int Price(int type, int tier) { return DoomerfallAmmo.Types[type].basePrice * Tiers[tier].priceMul; }
        internal static float Weight(int type, int tier) { return DoomerfallAmmo.Types[type].baseWeightKg * Tiers[tier].weightMul; }
        internal static int Stack(int type) { return ShopPack[type]; }

        // A stack saves its own value, and a new stack merges into an old one, so stacks from before a price change are
        // brought to the table's price. Returns how many stacks changed.
        internal static int Reprice(ItemCollection items)
        {
            int changed = 0;
            for (int i = 0; items != null && i < items.Count; i++)
            {
                DoomerfallAmmoItem ammo = items.GetItem(i) as DoomerfallAmmoItem;
                if (ammo == null || ammo.AmmoType < 0)
                    continue;
                int price = Price(ammo.AmmoType, ammo.Tier);
                if (ammo.value != price) { ammo.value = price; changed++; }
            }
            return changed;
        }

        // An ammo's tags (such as reduced_noise), shown as player state while it is loaded (owner, 2026-11-24). None exist
        // yet: Silver's creature bonus and the quiet tag are backlog items. They show under Doom's loaded ammo icon.
        static readonly string[] NoTags = new string[0];
        internal static string[] Tags(int type, int tier) { return NoTags; }

        // What each shell and bullet does, in the owner's item text (work/notes/20261213-ammo-types-proposal.md, "Item
        // descriptions", card ammotypes/07), checked against the measured numbers of cards 02-04. "Quiet" is left out
        // until elven-ammo-quiet is built, and "Kicks hard" until the recoil card (ammotypes 09) is.
        static readonly string[][] Descriptions =
        {
            new[] {
                "Ordinary rounds. No damage bonus.",
                "Harder rounds with a bigger charge. +20% damage.",
                "Silvered rounds. +10% damage.",
                "Two bullets in every round. 40% more damage in total.",
                "Bursts on impact and throws fragments into whatever stands behind. +35% damage.",
                "Passes through one enemy and into the next. +20% damage.",
                "Turns any bullet gun into a small shotgun. Wildly inaccurate. Up to +85% damage.",
                "A tenth of the weight, and stronger than steel. +40% damage.",
                "Your gun fires half as fast. Each shot deals more than triple damage and passes through one enemy.",
                "Passes through one enemy and sets targets alight. They burn for as much again. +50% damage before burning.",
            },
            new[] {
                "Ordinary buckshot. No damage bonus.",
                "A single heavy slug carries the whole blast. Accurate at range. +20% damage.",
                "Silvered buckshot. +10% damage.",
                "Twice the pellets, each lighter. 30% more damage in total.",
                "Two slugs in one shell, loaded hot. +35% damage.",
                "Half the pellets, each far deadlier. They punch through to the next enemy. +20% damage.",
                "Bladed shot that leaves its target bleeding for 3 seconds. +100% damage, bleeding included.",
                "Nearly weightless, and it hits harder than it should. +40% damage.",
                "A storm of black grit. Devastating up close, spent at long range. +300% damage at arm's length.",
                "Tears through one enemy and into the next, and sets its targets alight. They burn for as much again. +50% damage before burning.",
            },
        };

        // Shells and bullets whose shot or hit Doom changes (DoomerfallAmmoShells.zs, DoomerfallAmmoBullets.zs,
        // DoomerfallAmmoHits.zs). A gun the ammo cannot change (one that fires projectiles or a rail, or a fixed pattern)
        // gets the material's general bonus instead (their Unreached), with no other effect.
        static readonly int[][] Changed = { new[] { 3, 4, 5, 6, 8, 9 }, new[] { 1, 3, 4, 5, 6, 8, 9 } };

        static string Unchanged(int type, int tier)
        {
            if (type >= Changed.Length || Array.IndexOf(Changed[type], tier) < 0)
                return null;
            return string.Format("Guns it cannot change, such as those that fire projectiles, get +{0:0}% damage instead{1}.",
                Tiers[tier].baseBonus * 100, type == Bullets && tier == 8 ? " and still fire half as fast" : "");
        }

        internal static string BonusText(int type, int tier)
        {
            if (type < Descriptions.Length)
                return Descriptions[type][tier];
            double b = Bonus(type, tier);
            DoomerfallAmmo.AmmoType a = DoomerfallAmmo.Types[type];
            if (tier == Regular)
                return b <= 0 ? "No damage bonus." : string.Format("+{0:0}% damage.", b * 100);
            return string.Format("{0} {1}: +{2:0}% damage with every gun that fires {1}.", Tiers[tier].name, a.lowerName, b * 100);
        }

        // The info popup: what the ammo does, including its bonus (owner, 2026-11-24). Daggerfall's message box does not
        // wrap, so the text is broken into lines here.
        internal static TextFile.Token[] Info(int type, int tier, int count)
        {
            List<string> lines = new List<string>();
            lines.Add(string.Format("{0} ({1})", Name(type, tier), count));
            Wrap(BonusText(type, tier), lines);
            string unchanged = Unchanged(type, tier);
            if (unchanged != null)
                Wrap(unchanged, lines);
            lines.Add(string.Format("Each round weighs {0:0.###} kg and is worth {1} gold.", Weight(type, tier), Price(type, tier)));
            return DaggerfallUnity.Instance.TextProvider.CreateTokens(TextFile.Formatting.JustifyCenter, lines.ToArray());
        }

        const int LineWidth = 48; // characters, about the width of the weight and price line

        static void Wrap(string text, List<string> lines)
        {
            string line = "";
            foreach (string word in text.Split(' '))
            {
                if (line.Length > 0 && line.Length + 1 + word.Length > LineWidth)
                {
                    lines.Add(line);
                    line = "";
                }
                line = line.Length == 0 ? word : line + " " + word;
            }
            if (line.Length > 0)
                lines.Add(line);
        }

        // ---- Colour tints ------------------------------------------------------------------------------------------

        static readonly Dictionary<long, Texture2D> tinted = new Dictionary<long, Texture2D>();

        // Doom's sprite recoloured along the material's ramp by brightness, as Daggerfall dyes metal items.
        internal static Texture2D Tinted(Texture2D source, int type, int tier)
        {
            if (!source || !source.isReadable)
                return null; // The untinted picture is shown instead.
            long key = ((long)source.GetInstanceID() << 8) | (long)(type * 16 + tier);
            Texture2D cached;
            if (tinted.TryGetValue(key, out cached) && cached)
                return cached;
            Color32[] pixels = source.GetPixels32();
            Color32 dark = Tiers[tier].dark, light = Tiers[tier].light;
            for (int i = 0; i < pixels.Length; i++)
            {
                Color32 p = pixels[i];
                float lum = (0.3f * p.r + 0.59f * p.g + 0.11f * p.b) / 255f;
                Color32 c = Color32.Lerp(dark, light, lum);
                c.a = p.a;
                pixels[i] = c;
            }
            Texture2D result = new Texture2D(source.width, source.height, TextureFormat.ARGB32, false);
            result.filterMode = source.filterMode;
            result.SetPixels32(pixels);
            result.Apply(false, false);
            tinted[key] = result;
            return result;
        }

        // ---- Shop stock --------------------------------------------------------------------------------------------

        // Adds ammo to a shop shelf being restocked (DaggerfallLoot.StockShopShelf and the shop ledger). The ammo comes as
        // shop lots (DoomerfallShopLots.StockAmmo, storeammo 02): which shops carry which ammo, and how much, is the
        // "ammo" records in Resources/Doomerfall/ShopLots.txt.
        internal static void StockShop(PlayerGPS.DiscoveredBuilding building, ItemCollection items)
        {
            if (!DoomerfallAmmo.IsRegistered || items == null)
                return;
            PlayerGPS gps = GameManager.HasInstance ? GameManager.Instance.PlayerGPS : null;
            DoomerfallShopLots.StockAmmo(building, gps != null ? gps.CurrentMapID : 0, gps != null ? gps.CurrentRegionName : "", items);
        }
    }
}
