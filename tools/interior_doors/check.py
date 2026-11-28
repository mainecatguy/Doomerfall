"""Check step for interior doors: does a converted building interior carry its Daggerfall interior doors?

For a sample of houses and shops in one location group it prints the building's RMB interior door records (what
DaggerfallInterior.AddActionDoors swings) next to everything door-like in the converter's output: the UDMF map's
line specials and thing types, the DDDOORS and DFGATES lumps, and the DDTOWN exit lines.

Usage: python tools/interior_doors/check.py [--group 7154] [--converter EXE] [--out DIR] [--count 5]
Generated files go to --out, which must be outside the repository.
"""
import argparse, collections, re, struct, subprocess, sys, zlib

ap = argparse.ArgumentParser()
ap.add_argument("--group", type=int, default=7154)
ap.add_argument("--converter", default=r"D:\dev\DoomDaggerfall-build\interiordoors\bin\DungeonConverter.exe")
ap.add_argument("--out", default=r"D:\dev\DoomDaggerfall-build\interiordoors\out")
ap.add_argument("--arena2", default=r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2")
ap.add_argument("--count", type=int, default=5)
args = ap.parse_args()

HOUSES = {"House1", "House2", "House3", "House4", "House5", "House6", "HouseForSale"}
SHOPS = {"Alchemist", "Armorer", "Bookseller", "ClothingStore", "FurnitureStore", "GemStore", "GeneralStore",
         "PawnShop", "WeaponSmith", "Library", "Bank"}


def run(*extra):
    p = subprocess.run([args.converter, "--group", *map(str, extra), "--arena2", args.arena2], capture_output=True, text=True, timeout=180)
    return p.returncode, p.stdout + p.stderr


def lumps(path):
    with open(path, "rb") as f:
        if f.read(4) != b"DDT3":
            sys.exit("not a cache file: " + path)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def textmap(wad):
    count, table = struct.unpack("<ii", wad[4:12])
    for i in range(count):
        at, size, name = struct.unpack("<ii8s", wad[table + 16 * i: table + 16 * i + 16])
        if name.rstrip(b"\0") == b"TEXTMAP":
            return wad[at:at + size].decode("ascii", "replace")
    return ""


code, text = run(args.group, "--interior-door-census")
if code:
    sys.exit(text)
# The location name may hold spaces.
census = [dict(id=int(m[1]), type=m[2], loc=m[3], block=m[4], n=int(m[5]), detail=m[6]) for m in
          (re.match(r"DOORS (\d+) (\S+) (.*) (\S+:\d+) records (\d+) ?(.*)", l) for l in text.splitlines()) if m]
print([l for l in text.splitlines() if l.startswith("ALLBLOCKS")][0])
def sample(types):
    """One building per type and block first, then fill up, so the sample covers different layouts."""
    picked, seen = [], set()
    pool = [c for c in census if c["type"] in types and c["n"] > 0]
    for c in pool:
        key = (c["type"], c["block"].split(":")[0])
        if key not in seen and c["type"] not in {p["type"] for p in picked}:
            seen.add(key); picked.append(c)
    for c in pool:
        if len(picked) >= args.count: break
        if c["block"].split(":")[0] not in {p["block"].split(":")[0] for p in picked}: picked.append(c)
    return picked[:args.count]


houses, shops = sample(HOUSES), sample(SHOPS)
print(f"group {args.group}: {len(census)} buildings, {sum(c['n'] > 0 for c in census)} with interior door records, "
      f"{sum(c['n'] for c in census)} records")
for kind, sample in (("house", houses), ("shop", shops)):
    for c in sample:
        sid = c["id"]
        ddt = rf"{args.out}\S{sid}.ddt"
        code, out = run(sid, "--ddt", ddt, "--out", rf"{args.out}\work\{sid}")
        if code:
            print(f"{kind} {sid} {c['type']} FAILED: {out.strip().splitlines()[-1]}")
            continue
        l = lumps(ddt)
        tm = textmap(l["MAPWAD"])
        specials = collections.Counter(int(m) for m in re.findall(r"\bspecial\s*=\s*(\d+)", tm))
        things = collections.Counter(int(m) for m in re.findall(r"thing\s*(?://[^\n]*)?\s*\{[^}]*?\btype\s*=\s*(\d+)", tm))
        polyobj = len(re.findall(r"\bpolyobj", tm, re.I))
        info = l["DDTOWN"].decode().splitlines()
        exits = sum(x.startswith("exit ") for x in info)
        ddd = [x for x in l["DDDOORS"].decode().splitlines() if x.strip()]
        gates = [x for x in l["DFGATES"].decode().splitlines() if x.strip()]
        print(f"{kind} {sid} {c['type']} {c['loc']} {c['block']}: door records {c['n']} [{c['detail']}] -> "
              f"line specials {dict(specials) or 'none'}, thing types {dict(things) or 'none'}, polyobj refs {polyobj}, "
              f"DDDOORS {len(ddd)}, DFGATES {len(gates)}, exit planes {exits}, lumps {sorted(l)}")
