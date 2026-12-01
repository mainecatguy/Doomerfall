"""Foliage along the horizon per crossing.py frame: the share of dark, tree-coloured pixels in a band just above and
below the horizon line, where the distant treeline stands. A gap is a frame far below its neighbours.

    python tools/foliagepop/band.py <run dir> [first tic] [last tic] [--every 1|2]

Prints one line per frame and the lowest frame's ratio to the median. Frames as sheet.py numbers them.
"""
import statistics
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from sheet import ordered  # noqa: E402


def foliage(path, top=0.22, bottom=0.36):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    n = hits = 0
    for y in range(int(h * top), int(h * bottom)):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            n += 1
            hits += g < 90 and r < 90 and b < 70 and g >= b	# tree leaves and trunks; not sky, mountains or lit grass
    return hits / n


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    every = 2 if "--every" in sys.argv and sys.argv[sys.argv.index("--every") + 1] == "2" else 1
    if every == 2:
        args = [a for a in args if a != "2"]
    folder = args[0]
    first = int(args[1]) if len(args) > 1 else 120
    last = int(args[2]) if len(args) > 2 else 170
    frames = ordered(folder)
    rows = []
    for t in range(first, last + 1):
        i = t // every - 1 if every == 2 else t - 1
        if (every == 2 and t % 2) or not 0 <= i < len(frames):
            continue
        rows.append((t, foliage(frames[i])))
    med = statistics.median(v for _, v in rows)
    for t, v in rows:
        print(f"tic {t}: {v:.4f}{'  <-- gap' if v < 0.6 * med else ''}")
    low = min(rows, key=lambda r: r[1])
    print(f"lowest tic {low[0]}: {low[1] / med:.2f} of median {med:.4f}")


if __name__ == "__main__":
    main()
