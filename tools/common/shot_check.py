"""Shared screenshot sanity check for tests under tools/.

On the hidden desktop a minimized UZDoom window can render at 320x200, and a Daggerfall Unity window can come out
black, so a test that passes or fails on a screenshot must first check that the picture shows something.

A screenshot is rejected when:
  - its size is not the size the test asked for (the game's window size), or
  - it is blank: 99% or more of its pixels are within 8 levels (on every channel) of its most common color.

Use from a test (add tools/common to sys.path first):
    import shot_check
    problem = shot_check.problem(path, (1280, 800))   # None when the shot is fine, else a message
    shot_check.require(path, (1280, 800))             # raises ShotRejected with the message
    shot_check.warn(path, (1280, 800))                # prints "WARNING ..." and returns the message (or None)
Pass size=None to skip the size check (for a test whose window size is not fixed). For a UZDoom window asked for at
WxH, the expected size is shot_check.doom_screen(W, H) (the window size includes its frame).

Command line (handy for feeding it images by hand):
    python tools/common/shot_check.py [--size WxH] IMAGE...
Prints one line per image and exits 1 if any image is rejected.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

BLANK_SHARE = 0.99  # this share of pixels or more within TOLERANCE of one color means blank
TOLERANCE = 8
# UZDoom's windowed -width/-height (and win_w/win_h) include the window frame here: asking 1280x800 gives a 1252x721
# screen, and its screenshots are the screen (tools/hud_messages DOOM_BORDER; UZDoom's log "Resolution:").
DOOM_BORDER = (28, 79)


def doom_screen(width, height):
    """The screenshot size of a UZDoom window asked for at width x height."""
    return width - DOOM_BORDER[0], height - DOOM_BORDER[1]


class ShotRejected(Exception):
    pass


def _blank_share(image):
    """Largest share of pixels within TOLERANCE (on every channel) of one color, and that color.

    Tries two candidate centers: the most common exact color (a flat fill with a little drawn on it) and the
    per-channel median (a flat fill with noise, where no single exact color dominates)."""
    rgb = image.convert("RGB")
    total = rgb.width * rgb.height
    colors = rgb.getcolors(maxcolors=total)  # [(count, (r, g, b)), ...]; never None with maxcolors=total
    _, mode = max(colors)
    median = []
    for channel in range(3):
        seen = 0
        for value, count in enumerate(rgb.histogram()[channel * 256:(channel + 1) * 256]):
            seen += count
            if seen * 2 >= total:
                median.append(value)
                break
    best = (0.0, mode)
    for center in (mode, tuple(median)):
        near = sum(count for count, c in colors
                   if abs(c[0] - center[0]) <= TOLERANCE and abs(c[1] - center[1]) <= TOLERANCE
                   and abs(c[2] - center[2]) <= TOLERANCE)
        best = max(best, (near / total, center))
    return best


def problem(path, size=None):
    """Returns None if the screenshot at path is usable, else a short reason ("blank frame ...", "frame WxH ...")."""
    path = Path(path)
    if not path.exists():
        return f"no screenshot at {path}"
    try:
        with Image.open(path) as image:
            image.load()
            width, height = image.size
            if size is not None and (width, height) != tuple(size):
                return f"frame {width}x{height}, expected {size[0]}x{size[1]} ({path.name})"
            share, mode = _blank_share(image)
    except OSError as error:
        return f"unreadable screenshot {path.name}: {error}"
    if share >= BLANK_SHARE:
        return f"blank frame ({share:.1%} of pixels near color {mode}) ({path.name})"
    return None


def require(path, size=None):
    reason = problem(path, size)
    if reason:
        raise ShotRejected(reason)


def warn(path, size=None):
    reason = problem(path, size)
    if reason:
        print(f"WARNING screenshot check: {reason}", flush=True)
    return reason


def parse_size(text):
    width, height = text.lower().split("x")
    return int(width), int(height)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--size", type=parse_size, help="expected size, WxH")
    parser.add_argument("images", nargs="+")
    args = parser.parse_args(argv)
    bad = 0
    for image in args.images:
        reason = problem(image, args.size)
        print(f"{'REJECT' if reason else 'OK'} {image}" + (f": {reason}" if reason else ""))
        bad += bool(reason)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
