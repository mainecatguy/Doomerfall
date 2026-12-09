"""Heat that lives in the air: a persistent heat buffer the moving gun adds to (offline mock-up; test tool, nothing ships).

usage: python tools/offgas/heat_buffer.py --bg WORLD.png [--out DIR] [--guns RLCombatShotgun,RLMinigun]

Owner (2026-12-08):
- Heat rises fairly evenly from the topmost point of the weapon in every column. The barrel is almost always highest,
  so its heat leads by itself. Hands are never weapon.
- The heat rises over time. When the weapon moves, heat already in the air is not dragged along: the gun only adds
  its share where it is now.

Each frame the buffer (screen space, in 320x200 weapon pixels) moves up by RISE px, spreads sideways a little and
fades. Then the gun's top-edge sources at its current position are added in (max). The gun walks with Doom-style bob
for 1.5 s, stands still, and kicks back on three shots. Variants for each gun:
- buffer_metal: heat from the top edge of the metal only
- buffer_wood: heat from the top edge of the metal and wood
- glued: no buffer; the field is rebuilt around the gun each frame, for comparison
Writes <out>/<gun>_<variant>.gif and .apng.png: a heat-map animation (the field in red over the world, gun on top).
In the game this needs a heat texture kept from frame to frame (a small engine addition), shifted by the view's turn.
"""
import argparse, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heat_from_metal as HM            # noqa: E402

S = HM.S
FPS = 35
FRAMES = 105                            # 3 s
RISE = 1.2                              # weapon px per frame (about 150 px/s at 720p)
LENGTH = 21.0                           # weapon px of rise to fade to 1/e (strength .5 in heat_from_metal)
KEEP = np.exp(-RISE / LENGTH)
SHOTS = (60, 75, 90)                    # frames with a firing kick


def top_edge(area):
    src = np.zeros(area.shape)
    cols = np.nonzero(area.any(0))[0]
    top = area.argmax(0)
    src[top[cols], cols] = 1.0
    return src


def gun_offset(i):
    """Weapon offset (dx, dy) in weapon px: bob while walking (first 1.5 s), then still, plus recoil kicks."""
    t = i / FPS
    dx = dy = 0.0
    if t < 1.5:
        a = 2 * np.pi * t / 0.9
        fade = np.clip((1.5 - t) / 0.3, 0, 1)
        dx = 10 * np.cos(a) * fade
        dy = 5 * abs(np.sin(a)) * fade
    for s in SHOTS:
        if i >= s:
            dy += 7 * np.exp(-(i - s) / 3.0)
    return int(round(dx)), int(round(dy))


def shifted(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def rise_step(buf):
    k = int(RISE); f = RISE - k
    up = (1 - f) * np.roll(buf, -k, 0) + f * np.roll(buf, -k - 1, 0)
    up[-(k + 1):] = 0
    up = 0.2 * np.roll(up, 1, 1) + 0.6 * up + 0.2 * np.roll(up, -1, 1)
    return up * KEEP


def frame_image(bg, P, field, dx, dy):
    gun_s = HM.to_screen(shifted(P, dx, dy))
    fld = np.asarray(HM.to_screen((field.clip(0, 1) * 255).astype(np.uint8), order=1)).astype(float) / 255
    return HM.heat_view(Image.fromarray(bg), fld, gun_s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bg', required=True)
    ap.add_argument('--out', default=r'D:\dev\DoomDaggerfall-build\heatbuffer')
    ap.add_argument('--guns', default='RLCombatShotgun,RLMinigun')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bg = np.asarray(Image.open(a.bg).convert('RGB'))
    for gun in a.guns.split(','):
        P, metal, origin, F = HM.gun_data(gun)
        wood = HM.MT.analyse(P)['wd'] > .5
        areas = {'buffer_metal': metal > .5, 'buffer_wood': (metal > .5) | wood, 'glued': metal > .5}
        box = None
        for var, area in areas.items():
            src0 = top_edge(area)
            buf = np.zeros(src0.shape)
            imgs = []
            for i in range(FRAMES):
                dx, dy = gun_offset(i)
                src = shifted(src0, dx, dy)
                if var == 'glued':
                    field = shifted(HM.rise(src0, 0.5), dx, dy)          # the whole field moves with the gun
                else:
                    buf = np.maximum(rise_step(buf), src)
                    field = buf
                im = frame_image(bg, P, field, dx, dy)
                if box is None:
                    g = np.asarray(HM.to_screen(P))[..., 3] > 0
                    ys, xs = np.nonzero(g)
                    box = (max(xs.min() - 120, 0), max(ys.min() - 260, 0), min(xs.max() + 120, HM.W), HM.H)
                imgs.append(im.crop(box))
            HM.save(imgs, os.path.join(a.out, f'{gun}_{var}'))
            print(gun, var, 'top-edge px', int(src0.sum()))


if __name__ == '__main__':
    main()
