"""Heat-shimmer samples where the heat rises from the gun's metal (offline mock-up of the shader; test tool, nothing ships).

usage: python tools/offgas/heat_from_metal.py --bg WORLD.png [--out DIR] [--set body|even|guns|strength|falloff|front] [--maps-only]

The model:
- Heat sources are the metal pixels of the gun at rest. The metal mask comes from tools/material_tint (analyse).
- A gun with no metal (under MIN_METAL px) takes its heat from the front of the gun instead: its pixels within 24
  sprite px of the origin, fading with distance.
- Each source is weighted by its distance from the heat origin, the centroid of the gun's first muzzle flash
  (tools/flash_layers decompose). The falloff is none, gentle (down to 50% at 80 sprite px), even (down to 75%, and
  the risen field flattened by smoothstep(.12, .7)) or steep (exp, 30 px).
- Heat rises: row by row upward, the field is carried up, spreads sideways a little, and decays. Strength sets how high
  it gets (the same rule as the shader: plume length grows with strength).
- The world behind is shifted by drifting noise in proportion to the field (the shader's shift rule, doubled: 2 px at
  strength 1 at 720p, with a 60% floor). The gun is drawn on top, undistorted.
Writes <out>/<name>.gif and .apng.png (24 frames, 1/35 s apart, crop around the gun), <out>/<name>_heat.png (the heat
field in red over the frame) and <out>/stills.png. Uses DRLA sprites from GameMods/ExtractedData, so outputs stay
outside the repo.
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'flash_layers'))
sys.path.insert(0, os.path.join(HERE, '..', 'material_tint'))
import sprites as S                       # noqa: E402
import decompose as D                     # noqa: E402
import material_tint_F14 as MT            # noqa: E402

W, H = 1280, 720
SC = H / 200.0                            # 320x200 weapon space to 720p
X0 = (W - 320 * SC) / 2
MAX_SHIFT = H * 0.0028                    # px at strength 1: twice the first shimmer (owner: too minor)
EVEN_LO, EVEN_HI = 0.12, 0.7              # 'even': smoothstep on the risen field (owner: sides too weak, centre too strong)
BODY_GAIN = 0.04                          # 'body': how much each hot part passed over adds to the rising heat
MIN_METAL = 30                            # fewer metal pixels than this: heat comes from the front of the gun
FALLOFFS = {'none': lambda d: np.ones_like(d),
            'gentle': lambda d: 1 - 0.5 * np.clip(d / 80.0, 0, 1),
            'even': lambda d: 1 - 0.25 * np.clip(d / 80.0, 0, 1),
            'body': lambda d: 0.55 + 0.45 * np.exp(-d / 25.0),    # all metal warm, the barrel end hottest
            'steep': lambda d: np.exp(-d / 30.0)}


def gun_data(name):
    """Rest frame (canvas RGBA), metal mask, flash centroid (canvas px)."""
    fires, _ = D.decompose_gun(name, limit=1)
    k, pre, F, d = fires[0]
    P = d.pre if hasattr(d, 'pre') else S.frame(pre)
    fl = d.labels['flash']
    ys, xs = np.nonzero(fl)
    if not len(ys):
        ys, xs = np.nonzero(F[..., 3] > 0)
    origin = (ys.mean(), xs.mean())
    P = S.frame(pre)
    metal = MT.analyse(P)['m'] * (P[..., 3] > 0)
    return P, metal, origin, F


def front_of_gun(P, dist):
    """No metal: the gun's own pixels nearest the heat origin (the barrel end), fading out by 24 sprite px."""
    return (P[..., 3] > 0) * np.clip(1 - dist / 24.0, 0, 1)


def rise(src, strength):
    """Carry the source field upward: decay per row from the strength, a little sideways spread."""
    length = 6 + 30 * min(strength, 1.5)          # sprite rows to fall to about 1/e
    keep = np.exp(-1.0 / length)
    out = np.zeros_like(src)
    acc = np.zeros(src.shape[1])
    for y in range(src.shape[0] - 1, -1, -1):
        acc = acc * keep
        acc = 0.25 * np.roll(acc, 1) + 0.5 * acc + 0.25 * np.roll(acc, -1)
        acc = np.maximum(acc, src[y])
        out[y] = acc
    return out


def rise_sum(src, strength, gain=0.12):
    """'body': like rise, but heat adds up as it passes up over more hot metal (then a soft cap), so the body and receiver
    feed the plume instead of only the hottest pixel below counting."""
    length = 6 + 30 * min(strength, 1.5)
    keep = np.exp(-1.0 / length)
    out = np.zeros_like(src)
    acc = np.zeros(src.shape[1])
    for y in range(src.shape[0] - 1, -1, -1):
        acc = acc * keep
        acc = 0.25 * np.roll(acc, 1) + 0.5 * acc + 0.25 * np.roll(acc, -1)
        acc = acc + gain * src[y]
        out[y] = acc
    return 1 - np.exp(-2.5 * out)       # soft cap at 1


def source_view(P, src, box):
    """The gun with its heat sources painted on: orange-yellow where metal gives off heat, by how much."""
    a = P.astype(float).copy()
    ramp = np.array([[40, 40, 60], [150, 20, 10], [235, 100, 15], [255, 200, 60], [255, 250, 200.0]])
    t = np.clip(src, 0, 1) * (len(ramp) - 1)
    i = np.minimum(t.astype(int), len(ramp) - 2); f = (t - i)[..., None]
    col = ramp[i] * (1 - f) + ramp[i + 1] * f
    lum = a[..., :3].mean(-1, keepdims=True) / 255
    a[..., :3] = col * (0.55 + 0.45 * lum)          # heat colour, keeping a little of the gun's shading
    g = to_screen(a.clip(0, 255).astype(np.uint8))
    bgc = Image.new('RGB', (W, H), (25, 25, 30))
    bgc.paste(g, (0, 0), g)
    return bgc.crop(box)


def to_screen(canvas_img, order=0):
    """Canvas (640x480, grab point at OX,OY) to 1280x720 screen: weapon at rest is drawn with its top at 32 - topoffset."""
    x0 = X0 - S.OX * SC
    y0 = (32 - S.OY) * SC
    img = Image.fromarray(canvas_img)
    big = img.resize((int(img.width * SC), int(img.height * SC)), Image.NEAREST if order == 0 else Image.BILINEAR)
    out = Image.new(big.mode, (W, H), 0 if big.mode != 'RGBA' else (0, 0, 0, 0))
    out.paste(big, (int(round(x0)), int(round(y0))))
    return out


def noise(t, seed, scale):
    """Smooth value noise drifting upward, W x H."""
    rng = np.random.default_rng(seed)
    gh, gw = int(H / scale) + 3, int(W / scale) + 3
    g = rng.random((gh * 2, gw))
    off = t * 90.0 / scale                         # rises about 90 px/s
    fy = np.arange(H) / scale + off
    fx = np.arange(W) / scale
    y0 = np.floor(fy).astype(int) % (gh * 2); x0 = np.floor(fx).astype(int)
    ty = fy - np.floor(fy); tx = fx - np.floor(fx)
    ty = ty * ty * (3 - 2 * ty); tx = tx * tx * (3 - 2 * tx)
    y1 = (y0 + 1) % (gh * 2); x1 = x0 + 1
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    return (a * (1 - tx) + b * tx) * (1 - ty[:, None]) + (c * (1 - tx) + d * tx) * ty[:, None]


def warp(bg, dx, dy):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    sx = np.clip(xx + dx, 0, W - 1.001); sy = np.clip(yy + dy, 0, H - 1.001)
    x0 = sx.astype(int); y0 = sy.astype(int); fx = (sx - x0)[..., None]; fy = (sy - y0)[..., None]
    b = bg.astype(float)
    top = b[y0, x0] * (1 - fx) + b[y0, x0 + 1] * fx
    bot = b[y0 + 1, x0] * (1 - fx) + b[y0 + 1, x0 + 1] * fx
    return (top * (1 - fy) + bot * fy).clip(0, 255).astype(np.uint8)


def render(bg, gun, field, strength, frames=24):
    gun_s = to_screen(gun)
    fld = np.asarray(to_screen((field * 255).clip(0, 255).astype(np.uint8), order=1)).astype(float) / 255
    amp = MAX_SHIFT * (0.6 + 0.4 * min(strength, 1)) * max(strength, 1)
    out = []
    for i in range(frames):
        t = i / 35.0
        n1 = noise(t, 1, 14) + 0.5 * noise(t * 1.3, 2, 6)
        n2 = noise(t, 3, 14) + 0.5 * noise(t * 1.3, 4, 6)
        dx = (n1 / 1.5 - 0.5) * 2 * amp * fld
        dy = (n2 / 1.5 - 0.5) * 2 * amp * fld
        f = Image.fromarray(warp(bg, dx, dy))
        f.paste(gun_s, (0, 0), gun_s)
        out.append(f)
    return out, fld, gun_s


def heat_view(bg, fld, gun_s):
    a = np.asarray(bg).astype(float).copy()
    a[..., 0] = np.clip(a[..., 0] + fld * 220, 0, 255)
    im = Image.fromarray(a.astype(np.uint8)); im.paste(gun_s, (0, 0), gun_s)
    return im


def bbox(gun_s, fld):
    al = np.asarray(gun_s)[..., 3] > 0
    m = al | (fld > 0.03)
    ys, xs = np.nonzero(m)
    return (max(xs.min() - 40, 0), max(ys.min() - 40, 0), min(xs.max() + 40, W), H)


def save(imgs, base):
    w, h = imgs[0].size
    strip = Image.new('RGB', (w, h * 4))
    for i, f in enumerate(imgs[::6][:4]):
        strip.paste(f, (0, i * h))
    pal = strip.quantize(256, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in imgs]
    q[0].save(base + '.gif', save_all=True, append_images=q[1:], duration=29, loop=0, optimize=False)
    imgs[0].save(base + '.apng.png', save_all=True, append_images=imgs[1:], duration=29, loop=0)


SETS = {
    'even': [(g, 0.5, 'even') for g in ('RLPistol', 'RLCombatShotgun', 'RLBattleRifle', 'RLMinigun')]
            + [('RLCombatShotgun', 0.5, 'gentle')],
    # All metal warm, barrel hottest, heat adding up as it rises (owner: more heat from the rest of the gun).
    'body': [(g, 0.5, 'body') for g in ('RLPistol', 'RLCombatShotgun', 'RLDoubleShotgun', 'RLBattleRifle',
                                        'RLSniperRifle', 'RLMinigun')],
    'guns': [(g, 0.5, 'gentle') for g in ('RLPistol', 'RLCombatShotgun', 'RLBattleRifle', 'RLMinigun')],
    'strength': [('RLCombatShotgun', s, 'gentle') for s in (0.25, 0.5, 1.0)],
    # The no-metal rule, forced on guns that do have metal, to show it.
    'front': [('RLPistol', 0.5, 'gentle', 'front'), ('RLCombatShotgun', 0.5, 'gentle', 'front')],
    'falloff': [('RLCombatShotgun', 0.5, f) for f in ('none', 'gentle', 'steep')],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bg', required=True)
    ap.add_argument('--out', default=r'D:\dev\DoomDaggerfall-build\heatmetal')
    ap.add_argument('--set', choices=sorted(SETS), default='guns')
    ap.add_argument('--maps-only', action='store_true', help='heat maps only, no shimmer animation')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bg = np.asarray(Image.open(a.bg).convert('RGB'))
    cache, stills = {}, []
    for entry in SETS[a.set]:
        gun, strength, fall = entry[:3]
        force_front = len(entry) > 3
        if gun not in cache:
            cache[gun] = gun_data(gun)
        P, metal, origin, F = cache[gun]
        yy, xx = np.mgrid[0:P.shape[0], 0:P.shape[1]]
        dist = np.hypot(yy - origin[0], xx - origin[1])
        nometal = force_front or (metal > .5).sum() < MIN_METAL
        src = front_of_gun(P, dist) if nometal else metal * FALLOFFS[fall](dist)
        field = rise(src, strength)
        if fall == 'body' and not nometal:      # hottest below, plus a little for every hot part passed over
            field = np.maximum(field, rise_sum(src, strength, gain=BODY_GAIN))
        if fall in ('even', 'body') or nometal:
            k = np.clip((field - EVEN_LO) / (EVEN_HI - EVEN_LO), 0, 1)
            field = k * k * (3 - 2 * k)     # flatten: sides come up, the centre is capped, faint tails cut
        name = f'{gun}_s{strength:g}_' + ('front' if nometal else fall)
        if a.maps_only:
            gun_s = to_screen(P)
            fld = np.asarray(to_screen((field * 255).clip(0, 255).astype(np.uint8), order=1)).astype(float) / 255
            box = bbox(gun_s, fld)
        else:
            imgs, fld, gun_s = render(bg, P, field, strength)
            box = bbox(gun_s, fld)
            save([f.crop(box) for f in imgs], os.path.join(a.out, name))
        hv = heat_view(Image.fromarray(bg), fld, gun_s).crop(box)
        d = ImageDraw.Draw(hv)
        oy, ox = (32 - S.OY + origin[0]) * SC, X0 + (origin[1] - S.OX) * SC
        d.ellipse((ox - box[0] - 6, oy - box[1] - 6, ox - box[0] + 6, oy - box[1] + 6), outline=(0, 255, 255), width=2)
        if a.maps_only:     # two panels: sources on the gun | the rising field around it
            sv = source_view(P, src, box)
            two = Image.new('RGB', (hv.width * 2 + 8, hv.height), (40, 40, 40))
            two.paste(sv, (0, 0)); two.paste(hv, (hv.width + 8, 0)); hv = two
        hv.save(os.path.join(a.out, name + '_heat.png'))
        stills.append((name, hv))
        print(name, 'metal px', int((metal > .5).sum()), 'origin', tuple(round(v) for v in origin))
    hmax = max(s[1].height for s in stills)
    sheet = Image.new('RGB', (sum(s[1].width for s in stills), hmax + 24), (40, 40, 40))
    x = 0; dr = ImageDraw.Draw(sheet)
    for name, im in stills:
        sheet.paste(im, (x, 24)); dr.text((x + 4, 4), name, fill=(255, 255, 255)); x += im.width
    sheet.save(os.path.join(a.out, f'stills_{a.set}.png'))


if __name__ == '__main__':
    main()
