"""Proves tools/common/shot_check.py rejects what it should and accepts real frames.

Usage: python tools/common/shot_check_selftest.py [REAL_SCREENSHOT WxH ...]
Builds test images in a temporary folder: all black, one flat color, near-flat (+-8 noise), 320x200 with
content, and a 640x400 image with content. Optional extra arguments are real screenshots with their expected size,
which must be accepted. Exits 1 on any wrong verdict.
"""
import random
import sys
import tempfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shot_check  # noqa: E402


def busy(size, seed=1):
    rng = random.Random(seed)
    image = Image.new("RGB", size)
    image.putdata([(rng.randrange(256), rng.randrange(256), rng.randrange(256)) for _ in range(size[0] * size[1])])
    return image


def near_flat(size, base, spread, seed=2):
    rng = random.Random(seed)
    image = Image.new("RGB", size)
    image.putdata([tuple(min(255, max(0, b + rng.randint(-spread, spread))) for b in base)
                   for _ in range(size[0] * size[1])])
    return image


def mostly_flat_with_hud(size):
    """Black frame with a small drawn rectangle covering ~2% of pixels: must pass (it is above the 1% line)."""
    image = Image.new("RGB", size)
    w, h = size
    image.paste((200, 180, 40), (0, 0, int(w * 0.2), int(h * 0.1)))
    return image


def main():
    folder = Path(tempfile.mkdtemp(prefix="shot_check_"))
    want = (640, 400)
    cases = [  # (name, image, expect rejected, expected words in reason)
        ("black.png", Image.new("RGB", want), True, "blank frame"),
        ("flat_grey.png", Image.new("RGB", want, (90, 90, 90)), True, "blank frame"),
        ("near_flat.png", near_flat(want, (30, 60, 90), 8), True, "blank frame"),
        ("small_320x200.png", busy((320, 200)), True, "frame 320x200, expected 640x400"),
        ("black_rgba.png", Image.new("RGBA", want, (0, 0, 0, 255)), True, "blank frame"),
        ("busy.png", busy(want), False, ""),
        ("noisy_16.png", near_flat(want, (30, 60, 90), 16), False, ""),
        ("hud_on_black.png", mostly_flat_with_hud(want), False, ""),
    ]
    failures = 0
    for name, image, rejected, words in cases:
        path = folder / name
        image.save(path)
        reason = shot_check.problem(path, want)
        ok = bool(reason) == rejected and words in (reason or "")
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {reason or 'accepted'}")
    reason = shot_check.problem(folder / "missing.png", want)
    ok = bool(reason) and "no screenshot" in reason
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} missing.png: {reason}")
    args = sys.argv[1:]
    for path, size in zip(args[::2], args[1::2]):
        reason = shot_check.problem(path, shot_check.parse_size(size))
        failures += bool(reason)
        print(f"{'FAIL' if reason else 'ok  '} real {path}: {reason or 'accepted'}")
    print("RESULT", "PASS" if not failures else f"FAIL ({failures})")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
