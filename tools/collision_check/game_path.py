"""Which collision converter makes the map the running game loads, per place (test only, collisioncheck 01).

Usage: python tools/collision_check/game_path.py <DungeonConverter.dll> <out dir> <id> [<id> ...]

Ids are the engine's cache ids (dd_towncache.cpp): a town / dungeon exterior group (< 1000000), a building interior
space (1000000 + group * 1024 + building), or a runtime dungeon (30000000 + location id).

Each id is converted three times with the engine's own command line (StartConverter: --group <id> --ddt <file> --out
<work> --arena2 <dir>), once as is (what the game gets), once forced exact-shape and once forced grid. The game's
MAPWAD lump is then compared byte for byte with the other two. DD_GRID_SHAPE is removed from the environment, as a
normal launch (play.bat) has it unset.
"""
import hashlib
import os
import struct
import subprocess
import sys
import zlib

ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"


def lumps(path):
    """DDT3 file (CityExport.cs WriteDdt): magic, count, then name[8] size packed per entry, then zlib bodies."""
    data = open(path, "rb").read()
    assert data[:4] == b"DDT3", path
    count = struct.unpack_from("<i", data, 4)[0]
    at, heads = 8, []
    for _ in range(count):
        name = data[at:at + 8].rstrip(b"\0").decode()
        size, packed = struct.unpack_from("<ii", data, at + 8)
        heads.append((name, size, packed))
        at += 16
    out = {}
    for name, size, packed in heads:
        out[name] = zlib.decompress(data[at:at + packed])
        at += packed
    return out


def main():
    dll, out, ids = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3:]
    env = dict(os.environ)
    env.pop("DD_GRID_SHAPE", None)
    env.pop("DD_EXACT_SHAPE", None)
    for gid in ids:
        exterior = int(gid) < 1000000
        forced_exact = "--exact-town" if exterior else "--exact-shape"
        sums = {}
        for label, extra in (("game", []), ("exact", [forced_exact]), ("grid", ["--grid-shape"])):
            work = os.path.join(out, gid, label)
            os.makedirs(work, exist_ok=True)
            ddt = os.path.join(work, f"T{int(gid):05d}.ddt")
            # The .exe, as the engine runs it: runtime dungeons start their steps with Environment.ProcessPath.
            cmd = [dll[:-4] + ".exe", "--group", gid, "--ddt", ddt, "--out", work, "--arena2", ARENA2] + extra
            res = subprocess.run(cmd, capture_output=True, text=True, env=env)
            open(os.path.join(work, "convert.log"), "w").write(res.stdout + res.stderr)
            if res.returncode or not os.path.exists(ddt):
                sums[label] = f"failed ({res.returncode})"
                continue
            wad = lumps(ddt).get("MAPWAD")
            sums[label] = hashlib.sha1(wad).hexdigest()[:12] if wad else "no MAPWAD"
            if label == "game":
                sums["exacttown"] = "EXACTTOWN" in res.stdout
        game = sums["game"]
        verdict = "exact" if game == sums["exact"] and game != sums["grid"] else \
                  "grid" if game == sums["grid"] and game != sums["exact"] else "unclear"
        print(f"{gid}\tgame {game}\texact {sums['exact']}\tgrid {sums['grid']}\tEXACTTOWN line {sums.get('exacttown')}\t=> {verdict}", flush=True)


if __name__ == "__main__":
    main()
