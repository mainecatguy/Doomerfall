"""Tallies tools/loot_survey/run.py's log by kind and tier.

usage: python analyze.py <survey.log> <out.json>
"map" is what lies on the map after it loads; "crate" is what came out when every supply crate was then broken.
A pickup's tier is the DRLA file or folder that defines its class.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

DRLA = Path(r"D:\dev\DoomDaggerfall\GameMods\ExtractedData\DoomRL_Arsenal_1.1.5\actors")
WEAPON_TIERS = {"standard": "common", "basic": "assembled", "basicassemblies": "assembled", "advanced": "assembled",
                "advancedassemblies": "assembled", "master": "assembled", "masterassemblies": "assembled", "exotic": "exotic",
                "superior": "superior", "unique": "unique", "demonic": "demonic", "legendary": "legendary"}
GEAR_TIERS = {"normal": "common", "exotic": "exotic", "assembled": "assembled", "onyx": "O-mod", "superior": "superior",
              "unique": "unique", "demonic": "demonic", "legendary": "legendary"}


def definitions():
    found = {}
    for path in DRLA.rglob("*.txt"):
        rel = path.relative_to(DRLA).parts
        if rel[0] == "weapons":
            key = Path(rel[1]).stem.lower()
            kind, tier = "weapon", WEAPON_TIERS.get(key, key)
        elif rel[0] in ("armors", "boots"):
            m = re.match(r"(\w+?)(Armors|Boots)\.txt", path.name)
            if not m:
                continue
            kind, tier = ("armor" if rel[0] == "armors" else "boots"), GEAR_TIERS.get(m[1].lower(), m[1].lower())
        else:
            continue
        for name in re.findall(r"(?im)^\s*actor\s+(\w+)", path.read_text(errors="replace")):
            found[name.lower()] = (kind, tier)
    return found


FIXED = {
    "healthbonus": ("health", "bonus (+1)"), "stimpack": ("health", "stimpack"), "medikit": ("health", "medikit"),
    "armorbonuspickup": ("armor shard", "shard"),
    "clip": ("ammo", "small"), "shell": ("ammo", "small"), "rocketammo": ("ammo", "small"), "cell": ("ammo", "small"),
    "clipbox": ("ammo", "box"), "shellbox": ("ammo", "box"), "rocketbox": ("ammo", "box"), "cellpack": ("ammo", "box"),
    "soulsphere": ("powerup", "soulsphere"), "megasphere": ("powerup", "megasphere"), "aaaghsphere": ("powerup", "joke sphere"),
    "fireblusphere": ("powerup", "joke sphere"), "invulnerabilitysphere": ("powerup", "invulnerability"),
    "blursphere": ("powerup", "partial invisibility"), "berserk": ("powerup", "berserk"), "radsuit": ("powerup", "radiation suit"),
    "infrared": ("powerup", "light visor"), "allmap": ("map item", "computer map"), "trackingmap": ("map item", "tracking map"),
    "blueprintcomputer": ("map item", "blueprint computer"), "backpack": ("backpack", "common"),
    "hatredskull": ("skull", "skull"), "bloodskull": ("skull", "skull"), "fireskull": ("skull", "skull"),
    "supplycrate": ("supply crate", "crate"),
    "phasedevice": ("phase device", "common"), "homingphasedevice": ("phase device", "homing"),
    "recallphasedevice": ("phase device", "recall"), "experimentalphasedevice": ("phase device", "experimental"),
}
GIZMOS = {"drlax_dimensionalbox", "drlax_weaponrecycler", "drlax_modreviser", "drlax_modextractor", "drlax_familiardeployer",
          "drlax_demonstatueobject", "drlax_skullshrineobject", "drlax_tomeofsinsobject", "drlax_batteryplatformobject",
          "drlax_appraiserobject"}
IGNORE = re.compile(r"(card|yellowskull|redskull|blueskull)$|raritybeam|barrel|deadbody|gibbed|spawner|spot$|fog|smoke|crumb|flare", re.I)


def classify(cls, kind, defs):
    low = cls.lower()
    if low in GIZMOS:
        return ("gizmo", cls[6:])
    if low.startswith("drlax_"):
        return ("DRLAX item", cls[6:]) if kind == "inv" else ("DRLAX prop", cls[6:])
    low = re.sub(r"^dropped", "", low)
    name = re.sub(r"^rl", "", low)
    if name in FIXED:
        return FIXED[name]
    if name.endswith("moditem") or re.fullmatch(r"\w+mod", name):
        mod = re.sub(r"(mod)?item$|mod$", "", name)
        tier = {"bulk": "basic", "power": "basic", "agility": "basic", "technical": "basic", "armor": "armor mod"}.get(mod, "exotic")
        return ("modpack", tier)
    if "backpack" in name:
        return ("backpack", "special")
    for key in (low, re.sub(r"(worldspawnpickup|pickupspecial|pickup)$", "", low)):
        if key in defs:
            return defs[key]
    if IGNORE.search(low) or kind == "actor":
        return None
    return ("other", cls)


def main():
    defs = definitions()
    loads = Counter()
    counts = {"map": defaultdict(Counter), "crate": defaultdict(Counter)}  # map -> (kind, tier) -> n
    items = {"map": defaultdict(Counter), "crate": defaultdict(Counter)}    # (kind, tier) -> class -> n
    pending = []
    unknown = Counter()
    for line in Path(sys.argv[1]).read_text(errors="replace").splitlines():
        f = line.split("|")
        if f[0] == "LSMAP":
            pending = []
        elif f[0] == "LS":
            pending.append(f)
        elif f[0] == "LSEND":  # only whole loads count
            m = f[1]
            loads[m] += 1
            for _, tag, _, cls, kind, *_ in pending:
                what = classify(cls, kind, defs)
                if what is None:
                    unknown[cls] += 1
                    continue
                counts[tag][m]["|".join(what)] += 1
                items[tag]["|".join(what)][cls] += 1
    out = {"loads": loads, "per_map": {t: {m: {k: v / loads[m] for k, v in c.items()} for m, c in counts[t].items()} for t in counts},
           "items": {t: {k: dict(v.most_common()) for k, v in items[t].items()} for t in items}, "ignored": dict(unknown.most_common())}
    Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
    maps = sorted(loads)
    print("loads per map", dict(sorted(loads.items())))
    for tag in counts:
        print(f"\n{tag}: mean per map\nkind|tier " + " ".join(maps) + " | E2 mean")
        keys = sorted({k for m in maps for k in counts[tag][m]})
        for k in keys:
            row = [counts[tag][m][k] / loads[m] for m in maps]
            print(f"{k:32s} " + " ".join(f"{v:5.2f}" for v in row) + f" | {sum(row) / len(row):6.3f}")


if __name__ == "__main__":
    main()
