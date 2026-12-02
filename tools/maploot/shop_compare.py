"""maploot 02: shop gun rarity against the dungeon gun rates, by WeaponValues tier.

usage: python shop_compare.py [proposed gun_tier_keep percents, e.g. 100,100,50,50,67]

Dungeon side: each DRLA tier's rate (LootExport.cs targets, a typical dungeon of 44 room units and 47 hallway units)
spread over its guns by weight (LootTable.g.cs), then summed by each gun's shop tier. Shop side (DoomerfallShopLots.cs
PickGun): a tier is drawn by gun_tier_weights among tiers the shop's quality allows, and kept with
weapon chance x 5 x (21 - rarity) / 100, then x gun_tier_keep. Compared as each tier's share of all guns found, and per shop lot (3 rolls).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROOMS, HALLS = 44, 47
TARGETS = {  # per room, per hallway (LootExport.cs)
    "GunCommon": (0.099, 0.066), "GunExotic": (0.026, 0.017),
    "GunSuperior": (0.0026 * 0.11 / 0.173, 0.0013 * 0.11 / 0.173), "GunAssembled": (0.0026 * 0.063 / 0.173, 0.0013 * 0.063 / 0.173),
    "GunUnique": (0.0006, 0.0002), "GunDemonic": (0.0006 / 121 * 4, 0.0002 / 121 * 4), "GunLegendary": (0.0006 / 121 * 7, 0.0002 / 121 * 7),
}
TIERS = ["common", "uncommon", "rare", "veryrare", "legendary"]
RARITY = {"common": 4, "uncommon": 8, "rare": 12, "veryrare": 16, "legendary": 20}
CURRENT = [60, 30, 20, 10, 6]
WEAPON_CHANCE = {"weaponsmith": 70, "armorer/general store": 20}


def dungeon():
    rows = re.findall(r'\(LootKind\.(\w+), "(\w+)", "\w*", ([\d.]+), "\w*", "(\w*)"\)',
                      (ROOT / "tools/dungeon_converter/LootTable.g.cs").read_text())
    per = {t: 0.0 for t in TIERS}
    for kind in TARGETS:
        items = [(float(w), tier) for k, _, w, tier in rows if k == kind]
        total = sum(w for w, _ in items)
        rate = TARGETS[kind][0] * ROOMS + TARGETS[kind][1] * HALLS
        for w, tier in items:
            per[tier] += rate * w / total
    return per


def shop(keep, quality, chance, rolls=3, weights=CURRENT):
    allowed = [w if RARITY[t] <= quality else 0 for t, w in zip(TIERS, weights)]
    total = sum(allowed)
    return {t: rolls * a / total * chance * 5 * (21 - RARITY[t]) / 100 / 100 * k / 100 for t, a, k in zip(TIERS, allowed, keep)}


def share(d):
    s = sum(d.values())
    return {k: v / s for k, v in d.items()}


def main():
    proposed = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [100] * 5
    dun = dungeon()
    ds = share(dun)
    print(f"typical dungeon ({ROOMS} room units, {HALLS} hallway units): {sum(dun.values()):.1f} guns")
    print("| Shop tier | Dungeon guns | Dungeon share | Shop share now (q20) | Shop share proposed (q20) | Weaponsmith q20, per lot now | proposed | Weaponsmith q12, per lot now | proposed |")
    print("|---|---|---|---|---|---|---|---|---|")
    now20, new20 = shop([100] * 5, 20, 70), shop(proposed, 20, 70)
    now12, new12 = shop([100] * 5, 12, 70), shop(proposed, 12, 70)
    sn, sp = share(now20), share(new20)
    for t in TIERS:
        print(f"| {t} | {dun[t]:.4f} | {ds[t]:.2%} | {sn[t]:.2%} | {sp[t]:.2%} | {now20[t]:.4f} | {new20[t]:.4f} | {now12[t]:.4f} | {new12[t]:.4f} |")
    for name, chance in WEAPON_CHANCE.items():
        a, b = shop([100] * 5, 20, chance)["legendary"], shop(proposed, 20, chance)["legendary"]
        print(f"{name}, quality 20: legendary per lot {a:.4f} now, {b:.4f} proposed ({b / a:.2f}x)")
    print(f"dungeon: legendary-tier guns per typical dungeon {dun['legendary']:.4f}")


if __name__ == "__main__":
    main()
