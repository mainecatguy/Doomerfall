// Doomerfall: DRLA weapon mod packs as Daggerfall items, and the shop side of where they turn up (card weaponmods 01).
//
// A mod pack is a DoomerfallDoomItem named by its DRLA pickup class, like any Doom item the player takes. Daggerfall
// owns its price and weight: 600 gold for a basic pack, 1,800 for an exotic one, 0.5 kg, no material (owner and product
// owner, 2026-11-27). Using it hands it to Doom (DoomerfallDoomItems.Use), where DRLA's own mod pack use fits it to the
// gun in hand at once, without DRLA's "use again" step (owner, 2026-11-28; DoomerfallWeaponMods.zs UseNow); the gun then
// carries the mod in its saved state (DoomerfallGuns.zs). A pack Doom refuses stays in Daggerfall's inventory.
//
// Rarity follows DRLA's own spawners (ItemSpawners.txt): its "basic" packs are the non-rare ones, its "exotic" packs
// the rare ones. DRLA's armor mod pack and the joke Arti pack are not weapon mods and are left out.
//
// Where: only where Doom guns can appear, and about 1/25 as often as guns (owner, 2026-11-27). In shops each Doom gun a
// delivery stocks may bring a mod pack with it (its supplier's tinkering), so mods follow the gun rolls, the shop types
// that stock guns, the pawn shop's estate exception and the guns-off setting with no rules of their own. On top of that:
//   Shop lean   U-shaped, from the shop's location and building only: one shop in five is a tinkerer's (x4), the rest
//               rarely see one (x0.25), so the mean is 1 and the 1/25 target holds across shops. Leans, never bans.
//   Rarity      a pack is exotic 1 time in 4, so a rare pack is 1/3 as likely as a basic one.
//   Kind        half the time the delivery's supplier's own favourite pack of that rarity, else any of the four, so a
//               shop's suppliers (regulars plus the Pitman-Yor newcomer tail, DoomerfallShopIdentity) make its mods
//               recur by kind while new ones trickle in.
// Every draw is a hash of the shop, day, shelf and gun, never Unity's shared generator, so the ledger's seeded stream and
// every other item it stocks are exactly as before; mod packs go on the shelf on top of the delivery, never in place of
// anything. Dungeon drops are rolled by Doom on each fixed gun drop (DoomerfallWeaponMods.zs), with the same numbers.

using System;
using System.Collections.Generic;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Items;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallWeaponMods
    {
        internal const int BasicPrice = 600, ExoticPrice = 1800;
        internal const float WeightKg = 0.5f;
        internal const float PerGun = 1f / 25;          // mod packs per Doom gun, on average over shops
        internal const float ExoticShare = 0.25f;       // exotic : basic = 1 : 3
        internal const float TinkerShare = 0.2f, TinkerLean = 4f, PlainLean = 0.25f;   // mean lean 0.2 * 4 + 0.8 * 0.25 = 1
        internal const float FavouriteShare = 0.5f;

        internal static readonly string[] Basic = { "RLPowerModItem", "RLBulkModItem", "RLAgilityModItem", "RLTechnicalModItem" };
        internal static readonly string[] Exotic = { "RLFirestormModItem", "RLSniperModItem", "RLNanoModItem", "RLOnyxModItem" };

        internal static bool Is(string cls) { return IsBasic(cls) || IsExotic(cls); }
        internal static bool IsBasic(string cls) { return Array.IndexOf(Basic, cls) >= 0; }
        internal static bool IsExotic(string cls) { return Array.IndexOf(Exotic, cls) >= 0; }

        /// <summary>Gives a mod pack its weight and base price. Other items are left as they are.</summary>
        internal static void Apply(DoomerfallDoomItem item)
        {
            if (!Is(item.DoomClass))
                return;
            item.weightInKg = WeightKg;
            item.value = IsExotic(item.DoomClass) ? ExoticPrice : BasicPrice;
        }

        /// <summary>The info box of a mod pack.</summary>
        internal static TextFile.Token[] Info(DoomerfallDoomItem item)
        {
            List<string> lines = new List<string>
            {
                item.ItemName,
                IsExotic(item.DoomClass) ? "Weapon mod pack. Rarity: Rare" : "Weapon mod pack. Rarity: Common",
            };
            lines.AddRange(DoomerfallDoomItem.Wrap(item.DoomClass == "RLOnyxModItem"
                ? "Use it to make the Doom armor you wear indestructible."
                : "Use it to fit it to the gun in your hands.", 44));
            lines.Add(string.Format("Weight: {0:0.##} kilograms", item.weightInKg));
            return DaggerfallUnity.Instance.TextProvider.CreateTokens(TextFile.Formatting.JustifyCenter, lines.ToArray());
        }

        /// <summary>The shop's fixed mod lean (x4 for one shop in five, else x0.25), from its location and building only.</summary>
        internal static float Lean(int location, int buildingKey)
        {
            return Unit(Hash(location, buildingKey, 0x7417, 0x1EA9)) < TinkerShare ? TinkerLean : PlainLean;
        }

        /// <summary>Whether the loaded weapon set has DRLA's mod packs.</summary>
        internal static bool Available { get { return string.Equals(DoomerfallShopLots.GunSet, "DRLA", StringComparison.OrdinalIgnoreCase); } }

        /// <summary>
        /// The mod packs that come with the Doom guns in items (anything else there is ignored), added to into. salt
        /// keeps the regular supply and an exception lot apart. Draws only hashes, never Unity's generator.
        /// </summary>
        internal static void ForGuns(List<DaggerfallUnityItem> items, int location, PlayerGPS.DiscoveredBuilding building, int day, int shelf, int salt, List<DaggerfallUnityItem> into)
        {
            if (!Available)
                return;
            float chance = PerGun * Lean(location, building.buildingKey);
            int supplier = -1, gun = 0;
            foreach (DaggerfallUnityItem item in items)
            {
                DoomerfallDoomItem doom = item as DoomerfallDoomItem;
                if (doom == null || !doom.IsGun)
                    continue;
                uint h = Hash(Hash(location, building.buildingKey, day, shelf), salt, gun++, 0x30D5);
                if (Unit(h) >= chance)
                    continue;
                if (supplier < 0)
                    supplier = DoomerfallShopIdentity.For(location, building).Supplier(location, building.buildingKey, day);
                into.Add(DoomerfallDoomItem.Create(Pick(location, building.buildingKey, supplier, h), 0));
            }
        }

        // Rarity first (exotic 1 in 4), then the supplier's favourite of that rarity half the time, else any of the four.
        static string Pick(int location, int buildingKey, int supplier, uint h)
        {
            bool exotic = Unit(Hash((int)h, 1, 0, 0)) < ExoticShare;
            string[] pool = exotic ? Exotic : Basic;
            int index = Unit(Hash((int)h, 2, 0, 0)) < FavouriteShare
                ? (int)(Hash(location, buildingKey, supplier, exotic ? 0xE7 : 0xBA) % (uint)pool.Length)
                : (int)(Hash((int)h, 3, 0, 0) % (uint)pool.Length);
            return pool[index];
        }

        internal static bool IsPack(DaggerfallUnityItem item) { DoomerfallDoomItem d = item as DoomerfallDoomItem; return d != null && Is(d.DoomClass); }

        /// <summary>Whether a mod pack at this shelf position sells on this shop day: a hash, never Unity's generator.</summary>
        internal static bool SellsToday(int daySeed, int position, float chance) { return Unit(Hash(daySeed, position, 0x5E11, 0)) < chance; }

        static float Unit(uint h) { return (h >> 8) * (1f / 16777216f); }

        internal static uint Hash(int a, int b, int c, int d)
        {
            unchecked
            {
                uint h = 2166136261;
                foreach (int v in new[] { a, b, c, d })
                    for (int s = 0; s < 32; s += 8)
                        h = (h ^ (uint)((v >> s) & 0xFF)) * 16777619;
                h ^= h >> 16; h *= 0x7FEB352D; h ^= h >> 15; h *= 0x846CA68B; h ^= h >> 16;
                return h;
            }
        }
        static uint Hash(uint a, int b, int c, int d) { return Hash((int)a, b, c, d); }
    }
}
