"""Checks a menu_text.py --backdrop run: for each window in <run>/dfu-steps.txt, does Doom's screenshot show the paused
Doom game where Daggerfall's render leaves the screen open (alpha below 128)?

usage: backdrop_check.py <run folder>
Doom is paused for the whole test, so its view is the same frame throughout. The reference is the Doom screenshot of
the window that leaves the most screen open. Per window it prints the open share of the screen, how much of the open
area is not black (any channel above 4: Doom's old black backdrop is exactly 0, and a dark dungeon view is still above it), and the mean difference from the reference over the open area (rows below
100, past Doom's own screenshot messages). A window passes when at least 2% of the screen is open, at least 60% of the
open area is not black, and the mean difference is under 12 (of 255). Windows named video-* (cutscenes) pass when
they stay on black instead: under 2% open and Doom not visible. Exit code 1 if any window fails or has no
matching screenshot. Doom's screenshot is matched 1 s after Daggerfall's capture, else 2 s (windows close 2.5 s after).
"""
import datetime
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops


def shots_by_time(run):
    shots = {}
    for f in (run / "shots").glob("Screenshot_Doom_*.png"):
        m = re.search(r"_(\d{8})_(\d{6})", f.name)
        shots[datetime.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").time()] = f
    return shots


def rows(run):
    shots = shots_by_time(run)
    for line in (run / "dfu-steps.txt").read_text().splitlines():
        m = re.match(r"(\S+) (\d\d):(\d\d):(\d\d)\.\d+ top (\S+)", line)
        if not m:
            continue
        name, h, mi, s, top = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5)
        doom = shots.get(datetime.time(h, mi, min(59, s + 1))) or shots.get(datetime.time(h, mi, min(59, s + 2)))
        dfu = run / ("dfu-" + name + ".png")
        if not doom or not dfu.exists():
            yield name, top, None, None
            continue
        shot = Image.open(doom).convert("RGB")
        mask = Image.open(dfu).convert("RGBA").getchannel("A").resize(shot.size, Image.NEAREST).point(lambda a: 255 if a < 128 else 0)
        mask.paste(0, (0, 0, shot.size[0], 100))
        yield name, top, shot, mask


def main():
    run = Path(sys.argv[1])
    data = list(rows(run))
    measured = [(n, t, s, m, m.histogram()[255]) for n, t, s, m in data if s is not None]
    reference = max(measured, key=lambda r: r[4])[2] if measured else None
    failed = sum(1 for d in data if d[2] is None)
    for name, top, shot, mask in data:
        if shot is None:
            print(f"{name:18} {top:40} NO SCREENSHOT  FAIL")
            continue
        open_px = mask.histogram()[255]
        shown = sum(1 for (r, g, b), k in zip(shot.getdata(), mask.getdata()) if k and max(r, g, b) > 4)
        diff = ImageChops.difference(shot, reference).convert("L")
        total = sum(v for v, k in zip(diff.getdata(), mask.getdata()) if k)
        share = open_px / (shot.size[0] * shot.size[1])
        visible = shown / open_px if open_px else 0.0
        mean = total / open_px if open_px else 255.0
        if name.startswith("video-"):  # cutscenes are expected to stay on black: nothing open, Doom not visible
            ok = share < 0.02 and (open_px == 0 or visible < 0.05)
        else:
            ok = share >= 0.02 and visible >= 0.6 and mean < 12
        failed += not ok
        print(f"{name:18} {top:40} open {share:6.1%}  not black {visible:6.1%}  diff from Doom view {mean:5.1f}  {'PASS' if ok else 'FAIL'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
