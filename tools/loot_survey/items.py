"""Lists every item that can appear as E2 map loot, by kind and tier.

usage: python items.py <survey.log> [<survey.log> ...]
Code side: starts from what DRLA puts in place of each thing on E2M1-M9 (Ultra-Violence), plus the supply crate and the
spawners DRLAX's dead marines use, and follows every DropItem and spawn call. Load side: every class the logs hold.
"""
import re
import sys
from collections import Counter, defaultdict

import analyze
import report

# Stock classes of the E2 pickups and dead marines (from the WAD's THINGS), as DRLA's "replaces" names them.
E2_THINGS = """stimpack medikit healthbonus armorbonus clipbox shellbox rocketbox cellpack clip shell rocketammo cell
greenarmor bluearmor shotgun chaingun rocketlauncher plasmarifle chainsaw backpack soulsphere invulnerabilitysphere
berserk blursphere radsuit infrared allmap deadmarine gibbedmarine gibbedmarineextra""".split()
# Reached outside "replaces": crates once broken, and what DRLAX's dead marines leave.
EXTRA_ROOTS = """rlsupplycrate rlmodpackspawner rlrandomphasedevicespawner rlrocketlauncherspawner rlrandombackpackspawner
rlchaingunspawner rlrandomskullspawner""".split()
# Only for special game modes that the survey's stock settings do not use.
OTHER_MODES = re.compile(r"duke2|marathon(stimpack|medikit|healthcrate)|armageddon", re.I)
SUFFIX = re.compile(r"(worldspawnpickup|pickupspecial|pickupmodded|pickup|crateitem)$")


def actors():
    """name -> (display name, replaced class, referenced class names) for every DRLA actor."""
    found = {}
    for path in analyze.DRLA.rglob("*.txt"):
        text = re.sub(r"/\*.*?\*/", "", path.read_text(errors="replace"), flags=re.S)
        text = re.sub(r"//[^\n]*", "", text)
        heads = list(re.finditer(r"(?im)^\s*actor\s+(\w+)([^\n{]*)", text))
        for n, head in enumerate(heads):
            body = text[head.end():heads[n + 1].start() if n + 1 < len(heads) else len(text)]
            replaced = re.search(r"(?i)\breplaces\s+(\w+)", head[2])
            refs = re.findall(r'(?i)(?:DropItem\s+|A_SpawnItemEx\s*\(\s*|A_SpawnItem\s*\(\s*|A_CustomMissile\s*\(\s*)"(\w+)"', body)
            found[head[1].lower()] = (head[1], replaced[1].lower() if replaced else None,
                                      [r.lower() for r in refs if not OTHER_MODES.search(r)])
    return found


def base(cls):
    """One item per name: the pickup, set-piece and crate classes of a gun or armor are the same item."""
    name = re.sub(r"^dropped", "", cls, flags=re.I)
    name = re.sub(r"(?i)" + SUFFIX.pattern, "", name)
    return re.sub(r"^(RL|DRLAX_)", "", name, flags=re.I)


def main():
    defs = analyze.definitions()
    found = actors()
    todo = [name for name, (_, replaced, _) in found.items() if replaced in E2_THINGS] + EXTRA_ROOTS
    reached = set()
    while todo:
        name = todo.pop()
        if name in reached:
            continue
        reached.add(name)
        if name in found:
            todo += found[name][2]
    code = defaultdict(dict)  # (kind, tier) -> lower base -> display
    for name in reached:
        shown = found[name][0] if name in found else name
        what = analyze.classify(shown, "inv", defs)
        if what is None or what[0] in ("other", "supply crate", "DRLAX prop"):
            continue
        # Not pickups: a fitted mod's token, a spawner. ArtiModItem's only spawns are a crate state nothing jumps to and
        # a commented-out spawner line.
        low = shown.lower()
        if low.endswith("spawner") or low == "rlartimoditem" or (what[0] == "modpack" and not low.endswith("moditem")):
            continue
        code[what][base(shown).lower()] = base(shown)
    seen = defaultdict(Counter)
    shown_as = {}
    loads = 0
    for _, rows in report.loads_of(sys.argv[1:]):
        loads += 1
        for _, cls, kind, _, _ in rows:
            what = analyze.classify(cls, kind, defs)
            if what is None or what[0] in ("supply crate", "DRLAX prop"):
                continue
            key = base(cls).lower()
            seen[what][key] += 1
            shown_as[key] = base(cls)
    order = lambda k: (report.ORDER.index(k[0]) if k[0] in report.ORDER else 99,
                       report.TIERS.index(k[1]) if k[1] in report.TIERS else 99, k[1])
    print("## Every item that can appear\n")
    print(f"The number after an item is how many were logged in {loads} loads. Items under \"not seen\" are in DRLA's "
          "spawner tables but never came up.\n")
    for what in sorted(set(code) | set(seen), key=order):
        hit = ", ".join(f"{shown_as[k]} {n}" for k, n in seen[what].most_common())
        missed = ", ".join(sorted(v for k, v in code[what].items() if k not in seen[what]))
        print(f"**{what[0]}, {what[1]}** ({len(set(code[what]) | set(seen[what]))} items)")
        if hit:
            print(f"- seen: {hit}")
        if missed:
            print(f"- not seen: {missed}")
        print()


if __name__ == "__main__":
    main()
