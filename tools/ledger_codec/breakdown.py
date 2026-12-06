"""Where the bytes of compact death and pile records go (DoomerfallItemCodec's form), for the efficiency report.

usage: breakdown.py <DoomerfallItems.json> <DoomerfallMonsters.json>   (compact ones, e.g. ledger_codec.py's out\\new)
Decodes every item list and charges each byte to a field, the mask, or the list header; then splits each file into
item bytes, base64 overhead, and JSON (keys, other fields, punctuation).
"""
import base64
import json
import sys
from collections import Counter

FIELDS = ["uid", "shortName", "nativeMaterialValue", "dyeColor", "weightInKg", "drawOrder", "value1", "value2", "hits1", "hits2",
          "hits3", "stackCount", "enchantmentPoints", "message", "legacyMagic", "customMagic", "playerTextureArchive",
          "playerTextureRecord", "worldTextureArchive", "worldTextureRecord", "itemGroup", "groupIndex", "currentVariant",
          "isQuestItem", "questUID", "questItemSymbol", "trappedSoulType", "className", "poisonType", "potionRecipe", "repairData",
          "timeForItemToDisappear", "timeHealthLeechLastUsed", "artifactIndexBitfield"]
STRINGS = {"shortName", "customMagic", "questItemSymbol", "className", "repairData"}


def varint(b, i):
    v = shift = 0
    while True:
        x = b[i]
        i += 1
        v |= (x & 0x7F) << shift
        shift += 7
        if x < 0x80:
            return v, i


def decode(text, cost, seen):
    b = base64.b64decode(text[1:])
    i = 1
    count, j = varint(b, i)
    cost["list header"] += j
    i = j
    for _ in range(count):
        mask, j = varint(b, i)
        cost["mask"] += j - i
        i = j
        for bit, name in enumerate(FIELDS):
            if not mask >> bit & 1:
                continue
            seen[name] += 1
            start = i
            if name == "isQuestItem":
                continue
            if name == "weightInKg":
                mark, i = varint(b, i)
                if mark & 1:
                    i += 4
            elif name in STRINGS:
                mark, i = varint(b, i)
                if not mark & 1:
                    i += mark >> 1
            elif name == "legacyMagic":
                n, i = varint(b, i)
                for _ in range(n):
                    _, i = varint(b, i)
            else:
                _, i = varint(b, i)
            cost[name] += i - start
    assert i == len(b), "left over bytes"
    return count, len(b)


def report(title, lists, total):
    cost, seen = Counter(), Counter()
    items = raw = b64 = 0
    for text in lists:
        if not text:
            continue
        n, size = decode(text, cost, seen)
        items += n
        raw += size
        b64 += len(text)
    print(f"{title}: {len(lists)} records, {items} items; file {total:,} bytes = item bytes {raw:,} + base64 and form mark {b64 - raw:,} + JSON {total - b64:,}")
    print(f"  per item: {raw / max(items, 1):.1f} bytes before base64, {b64 / max(items, 1):.1f} after")
    for name, c in cost.most_common():
        print(f"  {name:24s} {c:7,} bytes  {c / max(items, 1):5.1f}/item  set on {seen.get(name, items)} items")


def main():
    items = json.load(open(sys.argv[1], encoding="utf-8"))
    report("piles", list(items["packed"].values()), len(open(sys.argv[1], "rb").read()))
    monsters = json.load(open(sys.argv[2], encoding="utf-8"))
    report("deaths", [d.get("items") for d in monsters["deaths"].values()], len(open(sys.argv[2], "rb").read()))


if __name__ == "__main__":
    main()
