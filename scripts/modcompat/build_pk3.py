"""Build modcompat.pk3, Doomerfall's compatibility pk3 for Schism and Walpurgis, from mods/modcompat/src.

Usage: build_pk3.py [out.pk3]   (default ../DoomDaggerfall-build/modcompat/modcompat.pk3, outside the repo)
Load it last, after doomerfall-drla.pk3, in bridged games that also load the patched Schism or Walpurgis copies
(scripts/modcompat/patch_mods.py). See mods/modcompat/README.md.
"""
import pathlib
import sys
import zipfile

REPO = pathlib.Path(__file__).resolve().parents[2]
SRC = REPO / "mods" / "modcompat" / "src"
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else REPO.parent / "DoomDaggerfall-build" / "modcompat" / "modcompat.pk3"
out.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(SRC.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(SRC).as_posix())
    z.write(REPO / "credits.txt", "credits.txt")  # Every distribution carries the credits (rifles 02, owner).
print("wrote", out)
