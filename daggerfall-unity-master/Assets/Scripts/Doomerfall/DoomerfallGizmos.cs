// Doomerfall: DRLA X gizmo kits in Daggerfall's treasure piles (gizmos 01). Runs only in a bridge session with guns.
//
// A kit is an ordinary Doom item (DoomerfallDoomItem, named by its Doom class in doomerfall-drla.pk3): using it in the
// inventory hands it to Doom, which sets the machine down where the player stands, and Daggerfall's location record
// keeps it there. Shops never stock kits: they stock only the guns in WeaponValues.txt.
//
// Every place has a fixed gizmo identity from its map id (LootSeed.GizmoIdentity), the same rule the dungeon converter
// uses for its Doom pickup spots (tools/dungeon_converter/PickupExport.cs GizmoIdentity): a chance of 4 * Share * v^3 for
// a fixed v, so most places have almost none and a few are full of them, and one favored kind. Each treasure pile then
// makes its own extra roll, added on top of its loot, so nothing else in the pile changes or is crowded out.
// On average a pile holds a kit Share of the time. maploot 02 (owner, 2026-12-01) replaced the old 2% with 66% of DRLA X's
// campaign rate, about 0.0066 gizmos per room: dungeon rooms give five sixths of it (LootExport.cs) and piles, at about
// 0.34 a room, the last sixth: 0.0011 / 0.34 = 0.32% a pile.

using DaggerfallWorkshop.Game.Items;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallGizmos
    {
        // The order of PickupGizmos in PickupExport.cs.
        internal static readonly string[] Kinds =
        {
            "DoomerfallGizmoFabricator", "DoomerfallGizmoReviser", "DoomerfallGizmoExtractor", "DoomerfallGizmoTome", "DoomerfallGizmoShrine",
        };
        internal const double Share = 0.0032;
        const double Favored = 0.7;

        /// <summary>Kits exist only with guns and DRLA (DRLA X ships with it here); an unknown gun set counts as DRLA.</summary>
        internal static bool Enabled
        {
            get
            {
                return DoomerfallBridge.SessionActive && DoomerfallShopLots.GunsEnabled
                    && (DoomerfallShopLots.GunSet == null || DoomerfallShopLots.GunSet == "DRLA");
            }
        }

        /// <summary>A place's gizmo chance per spot or pile, and its favored kind (index in Kinds). Only the map id goes in.</summary>
        internal static void Identity(long mapId, out double chance, out int favored)
        {
            ulong h = (ulong)(uint)LootSeed.Of(LootSeed.GizmoIdentity, null, mapId);
            double v = Unit(Mix(h, 1));
            chance = 4 * Share * v * v * v;
            favored = Mathf.Min(Kinds.Length - 1, (int)(Unit(Mix(h, 2)) * Kinds.Length));
        }

        /// <summary>The kit a pile gets from this roll, or null. Its own rolls, apart from the pile's other loot.</summary>
        internal static string PickFor(ulong roll, double chance, int favored)
        {
            if (Unit(Mix(roll, 1)) >= chance)
                return null;
            int kind = favored;
            if (Unit(Mix(roll, 2)) >= Favored)
                kind = Mathf.Min(Kinds.Length - 1, (int)(Unit(Mix(roll, 3)) * Kinds.Length));
            return Kinds[kind];
        }

        // A treasure pile (LootTables.GenerateLoot) just rolled its loot. As DoomerfallLockpick.AddLoot: the next value
        // of the seeded state, hashed with this roll's own salt, and that state is put back, so later rolls are unchanged.
        internal static void AddLoot(ItemCollection items)
        {
            if (items == null || !Enabled || !GameManager.HasInstance)
                return;
            UnityEngine.Random.State state = UnityEngine.Random.state;
            int next;
            try { next = UnityEngine.Random.Range(0, 1 << 30); }
            finally { UnityEngine.Random.state = state; }
            double chance;
            int favored;
            Identity(GameManager.Instance.PlayerGPS.CurrentMapID, out chance, out favored);
            string kit = PickFor((ulong)(uint)LootSeed.Of(LootSeed.GizmoPile, null, next), chance, favored);
            if (kit != null)
                items.AddItem(DoomerfallDoomItem.Create(kit, 0));
        }

        static double Unit(ulong h) { return (h >> 11) * (1.0 / (1UL << 53)); }

        // PickupExport.cs PickupMix.
        static ulong Mix(ulong h, long v)
        {
            h ^= (ulong)v + 0x9E3779B97F4A7C15UL + (h << 6) + (h >> 2);
            h ^= h >> 30; h *= 0xBF58476D1CE4E5B9UL;
            h ^= h >> 27; h *= 0x94D049BB133111EBUL;
            return h ^ (h >> 31);
        }
    }
}
