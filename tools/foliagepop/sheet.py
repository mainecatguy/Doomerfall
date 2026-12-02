"""Contact sheet of crossing.py frames around the handoff, in capture order.

    python tools/foliagepop/sheet.py <run dir> <out.png> [first tic] [last tic]

Frames are requested every tic from tic 1 of the walk, so frame i is tic i + 1.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw


def ordered(folder):
    def key(p):
        parts = p.stem.split("_")
        return (parts[3], int(parts[4]) if len(parts) > 4 else 0)
    return sorted(Path(folder).glob("Screenshot_*.png"), key=key)


def main():
    folder, out = sys.argv[1], sys.argv[2]
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 130
    last = int(sys.argv[4]) if len(sys.argv) > 4 else 152
    frames = ordered(folder)
    picks = [(t, frames[t - 1]) for t in range(first, last + 1) if 0 <= t - 1 < len(frames)]
    w, h, cols = 320, 180, 4
    sheet = Image.new("RGB", (w * cols, h * ((len(picks) + cols - 1) // cols)))
    for k, (tic, path) in enumerate(picks):
        im = Image.open(path).convert("RGB").resize((w, h))
        ImageDraw.Draw(im).text((4, h - 14), f"tic {tic}", fill=(255, 255, 0))
        sheet.paste(im, ((k % cols) * w, (k // cols) * h))
    sheet.save(out)


if __name__ == "__main__":
    main()
