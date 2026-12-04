"""Runs exact_view.py for both maps of every dungeon in an exact_compare.py output, at its biggest-room spot.

Usage: python exact_view_all.py <compare output .txt> <exact_compare out dir> <result .txt>
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
compare, out, result = sys.argv[1], sys.argv[2], sys.argv[3]
with open(result, "w") as res:
    for block in open(compare).read().split("== ")[1:]:
        slug = re.search(r"\((\w+)\)", block).group(1)
        x, y, z = re.search(r"biggest room spot: (-?\d+) (-?\d+) (-?\d+)", block).groups()
        for kind in ("grid", "exact"):
            r = subprocess.run([sys.executable, os.path.join(HERE, "exact_view.py"), os.path.join(out, kind, slug + ".wad"),
                                os.path.join(out, "view", f"{slug}_{kind}"), x, y, z, "0"], capture_output=True, text=True)
            res.write(f"== {slug} {kind} at {x} {y} {z}\n{r.stdout}")
            res.flush()
