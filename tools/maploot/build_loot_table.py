"""Builds the dungeon loot item table (maploot 02) for the converter and the Doomerfall mod from one list.

usage: python build_loot_table.py [--check-actors <actors.txt>]

Reads part 1's item list (work/notes/20261128-maploot-items.md: every DRLA / DRLAX item seen on E2, with counts) and
WeaponValues.txt (each gun's role, for dungeon leans and the shop comparison). Writes
  tools/dungeon_converter/LootTable.g.cs        the converter's kinds, items and weights
  mods/doomerfall/src/zscript/DoomerfallLootTable.zs   the marker's index -> class table (same order)
With --check-actors (a list of lower-case actor names from GameMods/ExtractedData), items whose class is missing are
reported and left out.

Weights within a tier: the counts seen in part 1's 441 loads where the tier had 50 or more sightings (DRLA's own
spawner weights show through); otherwise even (rare tiers were seen too few times to tell weights apart).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ITEMS = ROOT / "work/notes/20261128-maploot-items.md"
VALUES = ROOT / "daggerfall-unity-master/Assets/Resources/Doomerfall/WeaponValues.txt"
OUT_CS = ROOT / "tools/dungeon_converter/LootTable.g.cs"
OUT_ZS = ROOT / "mods/doomerfall/src/zscript/DoomerfallLootTable.zs"

# Part 1 section -> (loot kind, class pattern).
SECTIONS = {
    "weapon, common": ("GunCommon", "RL{}Pickup"),
    "weapon, exotic": ("GunExotic", "RL{}Pickup"),
    "weapon, superior": ("GunSuperior", "RL{}Pickup"),
    "weapon, assembled": ("GunAssembled", "RL{}Pickup"),
    "weapon, unique": ("GunUnique", "RL{}Pickup"),
    "weapon, demonic": ("GunDemonic", "RL{}Pickup"),
    "weapon, legendary": ("GunLegendary", "RL{}Pickup"),
    "modpack, basic": ("ModBasic", "RL{}"),
    "modpack, exotic": ("ModExotic", "RL{}"),
    "backpack, common": ("Backpack", "RL{}"),
    "backpack, special": ("Backpack", "RL{}Pickup"),
    "skull, skull": ("Skull", "RL{}"),
}
DRLAX = ("DrlaxItem", "DRLAX_{}")
# Lean families (WeaponValues kind -> family). Chainsaws and swords are melee.
FAMILY = {"pistol": "pistol", "shotgun": "shotgun", "smg": "bullet", "rifle": "bullet", "heavy": "bullet",
          "launcher": "launcher", "energy": "energy", "superweapon": "energy", "chainsaw": "melee", "greatsword": "melee"}
FAMILIES = ["pistol", "shotgun", "bullet", "launcher", "energy", "melee"]
STOCK_GUN = {"pistol": "Pistol", "shotgun": "Shotgun", "bullet": "Chaingun", "launcher": "RocketLauncher",
             "energy": "PlasmaRifle", "melee": "Chainsaw"}
STOCK_OTHER = {"ModBasic": "", "ModExotic": "", "Backpack": "Backpack", "Skull": "", "DrlaxItem": ""}


def weapon_values():
    out = {}
    for line in VALUES.read_text().splitlines():
        f = line.split()
        if len(f) >= 9 and f[0] == "weapon":
            for pickup in f[8].split(","):
                out[pickup.lower()] = (f[3], f[5])  # kind, shop tier
    return out


def main():
    actors = None
    if "--check-actors" in sys.argv:
        actors = set(Path(sys.argv[sys.argv.index("--check-actors") + 1]).read_text().split())
    values = weapon_values()
    rows, missing = [], []
    section = None
    for line in ITEMS.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\*\*(.+?)\*\*", line)
        if m:
            name = m[1]
            section = SECTIONS.get(name) or (DRLAX if name.startswith("DRLAX item") else None)
            continue
        if not section or not line.startswith("- "):
            continue
        seen = line.startswith("- seen:")
        for part in line.split(":", 1)[1].split(","):
            part = part.strip()
            if not part:
                continue
            bits = part.split()
            rows.append([section[0], section[1].format(bits[0]), int(bits[1]) if seen and len(bits) > 1 else 0])
    # Weights: counts where the kind had 50+ sightings, else even.
    by_kind = {}
    for r in rows:
        by_kind.setdefault(r[0], []).append(r)
    # Owner (2026-12-10): the BFG 9000 is uncommon. DRLA spawns it as a common gun; here it drops as an exotic one, as
    # often as the Nuclear BFG 9000 (weight 4), the other plain BFG in that group.
    for r in by_kind["GunCommon"]:
        if r[1] == "RLBFG9000Pickup":
            r[0], r[2] = "GunExotic", 4
    by_kind["GunCommon"] = [r for r in by_kind["GunCommon"] if r[0] == "GunCommon"]
    by_kind["GunExotic"] += [r for r in rows if r[1] == "RLBFG9000Pickup"]
    table = []
    for kind, items in by_kind.items():
        counted = sum(r[2] for r in items) >= 50
        for _, cls, n in items:
            if actors is not None and cls.lower() not in actors:
                missing.append(cls)
                continue
            weight = n if counted else 1
            if weight <= 0:
                continue
            fam, tier = "", ""
            if kind.startswith("Gun"):
                kv = values.get(cls.lower())
                if kv is None:
                    missing.append(cls + " (no WeaponValues entry)")
                    continue
                fam, tier = FAMILY.get(kv[0], "bullet"), kv[1]
            stock = STOCK_GUN[fam] if fam else STOCK_OTHER[kind]
            table.append((kind, cls, stock, weight, fam, tier))
    cs = ["// Generated by tools/maploot/build_loot_table.py from part 1's item list and WeaponValues.txt. Do not edit.",
          "// Dungeon loot items (maploot 02): kind, DRLA class, stock class, weight within its kind, gun family, shop tier.",
          "// The index of an entry is the arg0 of a DoomerfallLoot marker (DoomerfallLootTable.zs has the same order).",
          "static partial class Program", "{",
          "    static readonly (LootKind kind, string drla, string stock, double weight, string family, string shopTier)[] LootItems =",
          "    {"]
    for kind, cls, stock, w, fam, tier in table:
        cs.append(f'        (LootKind.{kind}, "{cls}", "{stock}", {w}, "{fam}", "{tier}"),')
    cs += ["    };", "    static readonly string[] LootFamilies = { " + ", ".join(f'"{f}"' for f in FAMILIES) + " };", "}", ""]
    OUT_CS.write_text("\n".join(cs), encoding="utf-8")
    zs = ["// Generated by tools/maploot/build_loot_table.py. Do not edit. The classes a DoomerfallLoot marker (arg0) can",
          "// become, in the dungeon converter's LootItems order (tools/dungeon_converter/LootTable.g.cs): DRLA first, then stock.",
          "class DoomerfallLootTable", "{"]
    # Constant arrays live inside the functions (ZScript); no comma after the last element.
    for fn, col in (("Drla", 1), ("Stock", 2)):
        zs += [f"\tstatic String {fn}(int i)", "\t{", "\t\tstatic const String classes[] =", "\t\t{"]
        zs += [",\n".join(f'\t\t\t"{t[col]}"' for t in table)]
        zs += ["\t\t};", "\t\treturn i >= 0 && i < classes.Size() ? classes[i] : \"\";", "\t}"]
    zs += ["}", ""]
    OUT_ZS.write_text("\n".join(zs), encoding="utf-8")
    kinds = {}
    for t in table:
        kinds[t[0]] = kinds.get(t[0], 0) + 1
    print(len(table), "items:", kinds)
    if missing:
        print("left out:", ", ".join(missing))


if __name__ == "__main__":
    main()
