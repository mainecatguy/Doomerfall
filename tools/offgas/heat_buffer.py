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
SMOOTH = 0.0                            # vertical spread per frame (set per variant)
SWEEP = False                           # lay heat along the gun's path between frames (set per variant)
OVERHEAT = 54.0                         # max heat: 1.5x the strength-1 length (6 + 30) of heat_from_metal
SHOTS = (60, 75, 90)
STILL = False                           # --still: the gun does not move (owner: motion hid the effect)                    # frames with a firing kick


def top_edge(area, length=LENGTH, edge=0.0):
    """Top pixel of every weapon column gives off heat. edge (0..1): columns that start lower get extra heat, so their
    plume travels further, making up that fraction of the height gap to the highest column. Heat fades as
    exp(-rise/length), so a source of exp(edge*drop/length) reaches edge*drop higher; with edge <= 1 it never passes
    the top of the highest column's plume."""
    src = np.zeros(area.shape)
    cols = np.nonzero(area.any(0))[0]
    top = area.argmax(0)
    drop = top[cols] - top[cols].min()
    src[top[cols], cols] = np.exp(edge * drop / length)
    return src


def gun_offset(i):
    """Weapon offset (dx, dy) in weapon px: bob while walking (first 1.5 s), then still, plus recoil kicks."""
    if STILL:
        return 0, 0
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


def rise_step(buf, keep=KEEP):
    k = int(RISE); f = RISE - k
    up = (1 - f) * np.roll(buf, -k, 0) + f * np.roll(buf, -k - 1, 0)
    up[-(k + 1):] = 0
    up = 0.2 * np.roll(up, 1, 1) + 0.6 * up + 0.2 * np.roll(up, -1, 1)
    if SMOOTH:      # heat also spreads up and down a little every frame, so older heat is smoother (spread grows with age)
        up = SMOOTH * (np.roll(up, 1, 0) + np.roll(up, -1, 0)) + (1 - 2 * SMOOTH) * up
    return up * keep


def deposit(src0, prev, cur):
    """The gun's heat for this frame. With sweep on, it is laid along the whole path from the last position to this
    one, and thinned by 1/sqrt(steps): a fast move gives weaker heat over a wider area, never a gap."""
    if not SWEEP or prev == cur:
        return shifted(src0, *cur)
    n = max(abs(cur[0] - prev[0]), abs(cur[1] - prev[1]))
    out = np.zeros_like(src0)
    for k in range(1, n + 1):
        t = k / n
        o = (int(round(prev[0] + (cur[0] - prev[0]) * t)), int(round(prev[1] + (cur[1] - prev[1]) * t)))
        out = np.maximum(out, shifted(src0, *o))
    return out / np.sqrt(n)


def to_fld(field):
    return np.asarray(HM.to_screen((field.clip(0, 1) * 255).astype(np.uint8), order=1)).astype(float) / 255


def frame_image(bg, P, field, dx, dy, over=0.0, metal=None):
    gun_s = HM.to_screen(shifted(P, dx, dy))
    im = HM.heat_view(Image.fromarray(bg), to_fld(field), gun_s)
    if over:        # heat over the weapon: `over` of the metal's own heat or the heat passing over it, if more
        on = np.maximum(field.clip(0, 1), shifted(metal, dx, dy)) * over
        a = np.asarray(im).astype(float).copy()
        k = to_fld(on) * (np.asarray(gun_s)[..., 3] > 0)
        a[..., 0] = np.clip(a[..., 0] + k * 220, 0, 255)
        im = Image.fromarray(a.astype(np.uint8))
    return im


def weapon_area(P, metal):
    """The weapon for the 30% fill, from the metal mask alone (owner: no new mask; fast): a sprite pixel with metal
    above and below it in its column and left and right of it in its row. Fills non-metal parts inside the gun
    (scope lens, slots); leaves out the hand outside the metal's outline. Four running max/min passes."""
    m = metal > .5
    al = P[..., 3] > 0
    up = np.maximum.accumulate(m, 0); down = np.maximum.accumulate(m[::-1], 0)[::-1]
    left = np.maximum.accumulate(m, 1); right = np.maximum.accumulate(m[:, ::-1], 1)[:, ::-1]
    return al & up & down & left & right


def open_top_edge(weap, al, length=LENGTH, edge=0.0):
    """Heat from the top weapon pixel of each column, but only where nothing (the hand) is above it, so all heat
    rises from the weapon into open air. Edge boost measured among those columns only."""
    cols = np.nonzero(weap.any(0))[0]
    top = weap.argmax(0)
    first = al.argmax(0)
    cols = cols[top[cols] == first[cols]]
    src = np.zeros(weap.shape)
    if len(cols):
        drop = top[cols] - top[cols].min()
        src[top[cols], cols] = np.exp(edge * drop / length)
    return src


def gun_weights(P, mode, weap=None):
    """How much of the shimmer reaches the gun sprite itself (weapon space).
    flat30: 30% everywhere on the gun. top: 55% at each column's top outline, fading to 0 over the upper third of the
    gun's height, so the grip end nearest the camera stays crisp."""
    al = P[..., 3] > 0
    if mode == 'none':
        return np.zeros(al.shape)
    if mode == 'flat30':
        return 0.3 * al
    if mode == 'flat30_weapon':
        return 0.3 * weap
    ys = np.nonzero(al.any(1))[0]
    third = (ys.max() - ys.min()) / 3.0
    top = al.argmax(0)
    d = np.arange(al.shape[0])[:, None] - top[None, :]
    return 0.55 * np.clip(1 - d / third, 0, 1) * al


def patch_gate(t, cover):
    """Below 30% heat the shimmer gets patchy instead of weaker (owner, 2026-12-09): drifting pockets of warm air,
    rising with the heat, cover `cover` of the screen; the rest does not shimmer. Each ripple keeps its full size."""
    if cover >= 1:
        return 1.0
    if cover <= 0:
        return 0.0
    n = HM.noise(t * 0.8, 7, 34) + 0.4 * HM.noise(t * 0.8, 8, 15)
    thr = np.quantile(n, 1 - cover)
    k = np.clip((n - thr) / 0.06 + 0.5, 0, 1)
    return k * k * (3 - 2 * k)


def shimmer_frame(bg, P, field, gunw, dx, dy, t, amp, cover=1.0):
    """World warped by the rising heat; the gun drawn on top, itself warped by gunw (the second pass in the game)."""
    n1 = HM.noise(t, 1, 14) + 0.5 * HM.noise(t * 1.3, 2, 6)
    n2 = HM.noise(t, 3, 14) + 0.5 * HM.noise(t * 1.3, 4, 6)
    gate = patch_gate(t, cover)
    ux, uy = (n1 / 1.5 - 0.5) * 2 * amp * gate, (n2 / 1.5 - 0.5) * 2 * amp * gate
    fld = to_fld(field)
    f = Image.fromarray(HM.warp(bg, ux * fld, uy * fld))
    gun_s = np.asarray(HM.to_screen(shifted(P, dx, dy)))
    gw = to_fld(shifted(gunw, dx, dy))
    if gw.any():
        gun_s = HM.warp(gun_s, ux * gw, uy * gw)
    g = Image.fromarray(gun_s)
    f.paste(g, (0, 0), g)
    return f


def over_gun(a, bg, modes=(('none', 'metal'), ('flat30', 'metal'), ('top', 'metal'))):
    """Owner: compare shimmer over the gun at max heat: none, flat 30%, and top-weighted."""
    amp = HM.MAX_SHIFT * 1.5             # overheat: strength 1.5
    global SMOOTH, SWEEP
    SMOOTH, SWEEP = 0.12, True
    for gun in a.guns.split(','):
        P, metal, origin, F = HM.gun_data(gun)
        weap = weapon_area(P, metal)
        keep = np.exp(-RISE / OVERHEAT)
        allfields = {}
        for srcmode in {sm for _, sm in modes}:
            if srcmode == 'metal':
                src0 = top_edge(metal > .5, OVERHEAT, 0.5)
            else:           # 'weapon': top metal pixel of each column, only where nothing (the hand) is above it
                src0 = open_top_edge(metal > .5, P[..., 3] > 0, OVERHEAT, 0.5)
            fields, buf, prev = [], np.zeros(src0.shape), gun_offset(0)
            if STILL:       # let the plume build up first, so every frame shown has the full plume
                for _ in range(140):
                    buf = np.maximum(rise_step(buf, keep), src0)
            for i in range(FRAMES):
                o = gun_offset(i)
                buf = np.maximum(rise_step(buf, keep), deposit(src0, prev, o)); prev = o
                fields.append((buf.copy(), o))
            allfields[srcmode] = fields
        g = np.asarray(HM.to_screen(P))[..., 3] > 0
        ys, xs = np.nonzero(g)
        box = (max(xs.min() - 120, 0), max(ys.min() - 340, 0), min(xs.max() + 120, HM.W), HM.H)
        zoom = (int(xs.mean()) - 110, ys.min() - 40, int(xs.mean()) + 110, ys.min() + 130)    # barrel, for 3x view
        for mode, srcmode in modes:
            gw = gun_weights(P, mode, weap)
            imgs, zim = [], []
            for i, (field, (dx, dy)) in enumerate(allfields[srcmode]):
                f = shimmer_frame(bg, P, field, gw, dx, dy, i / FPS, amp)
                imgs.append(f.crop(box))
                zim.append(f.crop(zoom).resize(((zoom[2] - zoom[0]) * 3, (zoom[3] - zoom[1]) * 3), Image.NEAREST))
            tag = mode if srcmode == 'metal' else f'{mode}_{srcmode}'
            HM.save(imgs, os.path.join(a.out, f'{gun}_over_{tag}'))
            HM.save(zim, os.path.join(a.out, f'{gun}_over_{tag}_zoom'))
            print(gun, mode)


LEVELS = (0.3, 0.5, 0.7, 1.0, 1.5, 2.0)


def level_params(h):
    """Heat level -> (rise length in weapon px, max shift in screen px). 100% = strength 1 (length 36, MAX_SHIFT);
    150% = the overheat look (length 54, +50% rise); below 100% the length follows heat_from_metal (6 + 30h).
    The shift grows in proportion to heat."""
    length = 6 + 30 * h if h < 1 else 36 * h
    return length, HM.MAX_SHIFT * h


CAL_X = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2, 1.4, 1.7, 2.0, 2.4, 2.8)


def visibility(bg, P, metal, x, frames=10, gap=3, params=None):
    """How much the eye sees at internal heat x: mean change in brightness between frames `gap` apart (35 fps), over
    the gun and the air above it, with the gun still. The shimmer is the only thing moving, so this is its motion."""
    length, amp = params or level_params(x)
    weap = weapon_area(P, metal)
    gw = gun_weights(P, 'flat30_weapon', weap)
    keep = np.exp(-RISE / length)
    src0 = open_top_edge(metal > .5, P[..., 3] > 0, length, 0.5)
    buf = np.zeros(src0.shape)
    for _ in range(200):
        buf = np.maximum(rise_step(buf, keep), src0)
    g = np.asarray(HM.to_screen(P))[..., 3] > 0
    ys, xs = np.nonzero(g)
    box = (max(xs.min() - 120, 0), max(ys.min() - 380, 0), min(xs.max() + 120, HM.W), HM.H)
    lum = []
    for i in range(frames + gap):
        f = np.asarray(shimmer_frame(bg, P, buf, gw, 0, 0, i / FPS, amp).crop(box)).astype(float)
        lum.append(f @ np.array([.299, .587, .114]))
    d = [np.abs(lum[i + gap] - lum[i]) for i in range(frames)]
    # mean change, then the share of pixels changing noticeably (more than 4, 8, 16 of 255): the eye misses tiny changes
    return [float(np.mean([x.mean() for x in d]))] + [float(np.mean([(x > t).mean() for x in d])) * 100 for t in (4, 8, 16)]


def calibrate(a, bg):
    rows = {}
    for gun in a.guns.split(','):
        P, metal, origin, F = HM.gun_data(gun)
        rows[gun] = [visibility(bg, P, metal, x) for x in CAL_X]
        for k, name in enumerate(('mean', '>4', '>8', '>16')):
            print(gun, name, ' '.join(f'{x:g}:{v[k]:.3f}' for x, v in zip(CAL_X, rows[gun])), flush=True)


# Owner: heat level is "as the eye sees", 0% = nothing visible. Measured (--set calibrate, minigun and shotgun): the
# share of pixels whose brightness changes by more than 16/255 between frames, relative to internal heat 1.0. That
# measure matches the owner's view of the old scale (internal .7 = 43% as visible as 1.0). The table inverts it:
# perceived heat -> internal heat. The old linear scale's 100% stays 100%.
PERCEIVED = ((0, 0), (0.1, 0.432), (0.2, 0.538), (0.3, 0.619), (0.5, 0.747), (0.7, 0.855), (1.0, 1.0), (1.5, 1.209),
             (2.0, 1.4))


def perceived_to_internal(h):
    p, x = zip(*PERCEIVED)
    return float(np.interp(h, p, x))


# Owner, review of the perceived scale: low levels rose too high, and should be a little more visible. So height and
# strength are split:
# - height: rise length = 36 x heat (150% = 54, the overheat +50%), at least 8 weapon px
# - strength: the shift that gives the target visibility at that height, found by bisection (--set split)
# - target: heat^0.8 of 100%'s visibility below 100% (a little more than proportional), heat itself above it
def split_length(h):
    return max(4.0, 36.0 * h)


def split_cover(h):
    """Share of the air that shimmers: all of it from 30% heat up, fading to none at 0%."""
    return min(h / 0.3, 1.0)


def split_target(h):
    return h ** 0.8 if h < 1 else h


# heat -> shift (screen px). Measured by split_calibrate (minigun + shotgun, 2026-12-09), then set by the owner for
# 30-100% (measured: 1.355, 1.607, 1.796, 1.985; 30% tried at 1.2, then 1.3); 150% and 200% as measured.
SPLIT_AMP = {0.0: 1.3, 0.1: 1.3, 0.2: 1.3, 0.3: 1.3, 0.5: 1.4, 0.7: 1.6, 1.0: 2.0, 1.5: 2.362, 2.0: 2.678}


def split_calibrate(a, bg, levels=LEVELS):
    guns = [HM.gun_data(g) for g in a.guns.split(',')]
    vis = lambda length, amp: np.mean([visibility(bg, P, m, 0, frames=6, params=(length, amp))[3] for P, m, _, _ in guns])
    ref = vis(36.0, HM.MAX_SHIFT)
    out = {}
    for h in levels:
        length, want = split_length(h), split_target(h) * ref
        lo, hi = 0.0, 4 * HM.MAX_SHIFT
        for _ in range(7):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if vis(length, mid) < want else (lo, mid)
        out[h] = round((lo + hi) / 2, 3)
        print(f'heat {h:g}: length {length:g}, shift {out[h]} px (old 100% = {HM.MAX_SHIFT:.2f})', flush=True)
    return out


def heat_levels(a, bg):
    """Owner: preview the metal-anchored shimmer (flat 30% over the weapon) at heat levels 30%..200%."""
    global SMOOTH, SWEEP
    SMOOTH, SWEEP = 0.12, True
    for gun in a.guns.split(','):
        P, metal, origin, F = HM.gun_data(gun)
        weap = weapon_area(P, metal)
        gw = gun_weights(P, 'flat30_weapon', weap)
        g = np.asarray(HM.to_screen(P))[..., 3] > 0
        ys, xs = np.nonzero(g)
        box = (max(xs.min() - 120, 0), max(ys.min() - 380, 0), min(xs.max() + 120, HM.W), HM.H)
        zoom = (int(xs.mean()) - 110, ys.min() - 40, int(xs.mean()) + 110, ys.min() + 130)
        for h in (a.only or LEVELS):
            if a.split:
                length, amp = split_length(h), SPLIT_AMP[h]
            else:
                length, amp = level_params(perceived_to_internal(h) if a.perceived else h)
            keep = np.exp(-RISE / length)
            src0 = open_top_edge(metal > .5, P[..., 3] > 0, length, 0.5)
            buf = np.zeros(src0.shape)
            for _ in range(200):
                buf = np.maximum(rise_step(buf, keep), src0)
            imgs, zim = [], []
            for i in range(FRAMES):
                buf = np.maximum(rise_step(buf, keep), src0)
                f = shimmer_frame(bg, P, buf, gw, 0, 0, i / FPS, amp, split_cover(h) if a.split else 1.0)
                imgs.append(f.crop(box))
                if not a.no_zoom:
                    zim.append(f.crop(zoom).resize(((zoom[2] - zoom[0]) * 3, (zoom[3] - zoom[1]) * 3), Image.NEAREST))
            tag = f'{gun}_heat{int(round(h * 100))}'
            HM.save(imgs, os.path.join(a.out, tag))
            if zim:
                HM.save(zim, os.path.join(a.out, tag + '_zoom'))
            print(tag, 'length', round(length, 1), 'shift px', round(amp, 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bg', required=True)
    ap.add_argument('--out', default=r'D:\dev\DoomDaggerfall-build\heatbuffer')
    ap.add_argument('--guns', default='RLCombatShotgun,RLMinigun')
    ap.add_argument('--set', choices=('first', 'edge', 'smooth', 'over', 'weapon', 'levels', 'calibrate'), default='smooth')
    ap.add_argument('--still', action='store_true', help='the gun does not move')
    ap.add_argument('--perceived', action='store_true', help='levels: heat level as the eye sees it')
    ap.add_argument('--only', type=float, nargs='*', help='levels: render only these heat levels (e.g. 0.3)')
    ap.add_argument('--no-zoom', action='store_true', help='levels: skip the barrel close-ups')
    ap.add_argument('--split', action='store_true', help='levels: height and strength split, strength calibrated first')
    a = ap.parse_args()
    global STILL
    STILL = a.still
    os.makedirs(a.out, exist_ok=True)
    bg = np.asarray(Image.open(a.bg).convert('RGB'))
    if a.set == 'over':
        return over_gun(a, bg)
    if a.set == 'calibrate':
        return calibrate(a, bg)
    if a.set == 'levels':
        if a.split and not SPLIT_AMP:
            SPLIT_AMP.update(split_calibrate(a, bg))
        return heat_levels(a, bg)
    if a.set == 'weapon':   # owner: flat 30%, but anchored on the weapon, not the hand
        return over_gun(a, bg, (('flat30', 'metal'), ('flat30_weapon', 'weapon')))
    for gun in a.guns.split(','):
        P, metal, origin, F = HM.gun_data(gun)
        wood = HM.MT.analyse(P)['wd'] > .5
        m = metal > .5
        if a.set == 'first':
            variants = {'buffer_metal': (m, LENGTH, 0, 0), 'buffer_wood': (m | wood, LENGTH, 0, 0),
                        'glued': (m, LENGTH, 0, 0)}
        else:       # owner review: edge boost, heat over the weapon, overheat (+50% rise at max heat)
            variants = {'plain': (m, LENGTH, 0, 0), 'edge': (m, LENGTH, 0.5, 0), 'edge_over': (m, LENGTH, 0.5, 0.3),
                        'overheat': (m, OVERHEAT, 0.5, 0.3)}
        if a.set == 'smooth':   # owner: no empty gaps when the gun bounces; weaker heat, not none
            variants = {'edge_over': (m, LENGTH, 0.5, 0.3, 0, False),
                        'smooth': (m, LENGTH, 0.5, 0.3, 0.12, True),
                        'smooth_overheat': (m, OVERHEAT, 0.5, 0.3, 0.12, True)}
        else:
            variants = {k: v + (0, False) for k, v in variants.items()}
        global SMOOTH, SWEEP
        box = None
        for var, (area, length, edge, over, SMOOTH, SWEEP) in variants.items():
            keep = np.exp(-RISE / length)
            src0 = top_edge(area, length, edge)
            buf = np.zeros(src0.shape)
            imgs = []
            prev = gun_offset(0)
            for i in range(FRAMES):
                dx, dy = gun_offset(i)
                src = deposit(src0, prev, (dx, dy)); prev = (dx, dy)
                if var == 'glued':
                    field = shifted(HM.rise(src0, 0.5), dx, dy)          # the whole field moves with the gun
                else:
                    buf = np.maximum(rise_step(buf, keep), src)
                    field = buf
                im = frame_image(bg, P, field, dx, dy, over, m.astype(float))
                if box is None:
                    g = np.asarray(HM.to_screen(P))[..., 3] > 0
                    ys, xs = np.nonzero(g)
                    box = (max(xs.min() - 120, 0), max(ys.min() - 340, 0), min(xs.max() + 120, HM.W), HM.H)
                imgs.append(im.crop(box))
            HM.save(imgs, os.path.join(a.out, f'{gun}_{var}'))
            print(gun, var, 'top-edge px', int(src0.sum()))


if __name__ == '__main__':
    main()
