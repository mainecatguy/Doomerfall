"""Row profile of screenshots: mean luma of the middle half of the frame, in 5% row bands from the horizon (50%) to
the bottom. Used to see the player torch's pool on the near ground (tools/lightparity/night.py).

usage: rows.py IMAGE [IMAGE ...]
"""
import sys

from PIL import Image


def profile(path):
    im = Image.open(path).convert("L").resize((320, 180))
    w, h = im.size
    out = []
    for i in range(10, 20):
        px = list(im.crop((w // 4, int(i * h / 20), 3 * w // 4, int((i + 1) * h / 20))).getdata())
        out.append(sum(px) / len(px))
    return out


if __name__ == "__main__":
    print("rows from 50% to 100% of the height, 5% each")
    for p in sys.argv[1:]:
        print(" ".join(f"{v:5.1f}" for v in profile(p)), " ", p[-48:])
