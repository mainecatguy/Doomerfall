"""Paired run for the interior map backdrop: enters Privateer's Hold from the town (door 187853213 in the demo's town
cache), then Doom's -dfuitest opens the map command inside, and Daggerfall's -dfmenubackdroptest captures the interior
automap as "automap-interior". Check the result with backdrop_check.py <out>.

usage: interior_run.py <demo folder> <out folder> [--timeout 120]
"""
import argparse
import struct
import subprocess
import sys
import zlib
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUP = 7154


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("demo")
    p.add_argument("out")
    p.add_argument("--timeout", type=int, default=120)
    a = p.parse_args()
    demo, out = Path(a.demo), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = demo / "data" / "cache" / f"T{GROUP:05d}.ddt"
    door = next(l.split() for l in lumps(cache)["DDDOORS"].decode().splitlines() if l.startswith("1 187853213"))
    harness = out / "interior_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "interior_harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "IBHarness" }\n')
    sys.exit(subprocess.call([sys.executable, str(HERE / "menu_text.py"), str(demo), str(out), "--size", "1920x1080",
                              "--backdrop", "--menu", "3", "--hover", "--timeout", str(a.timeout),
                              "--mod", str(harness), "--extra-uz", "+dd_ui_test_hold", "1"]))


if __name__ == "__main__":
    main()
