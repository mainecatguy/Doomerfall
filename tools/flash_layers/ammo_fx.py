"""Ammo flash effects (owner experiment, 2026-12-09). Each ammo is a small recipe of steps applied to a Decomp's flash.
Steps only read the layers decompose.py made; they never relabel pixels.

  size      resize.resize_flash (the glow fades with the kept share, as everywhere else)
  lance     add a thin pointed jet at the flash's far end, sized by the flash up to a cap. Goes before the colour steps,
            which then colour it as part of the flash
  colour    recolour.recolour: the whole flash, its halo and its light on the gun turn to a preset or an OKLab hue
  core      lift the inner flash and scale its chroma, fading to nothing at the rim: a bigger, hotter core, or a more colourful one
  fire      hue by heat: a warm yellow-white middle turning to the ammo's hue at the edge, so it still looks like fire.
            The light on the gun takes the edge hue
  light     set the hue of the light on the gun, where the edge hue is wrong for it; goes after fire
  rim_tint  turn the hue of the flash's outer (darker) band, fading to nothing toward the white core. Optionally lift its
            lightness and drain some chroma (pinker = lighter and softer than red).
  sparks    short streaks flying out of the flash's outer edge: a bright head on the outside, a tail that dims back into
            the flame, and a faint glow round the head, so each spark is a few pixels and points away from the muzzle
  speckles  scatter a few small coloured sparks over the flash, like powder burning (fixed seed per frame, so a sheet is stable;
            a game would reseed each shot)

The rim is measured on each pixel's OKLab lightness relative to the frame's own flash: the darkest flash pixels get the full
effect, pixels at the core's lightness get none."""
from dataclasses import replace
import numpy as np
import imgops as I
import resize as R
import recolour as C
import gun_metal as M

# The ten ammo tiers, lowest first. Sizes and colours: work/notes/20261213-ammo-types-proposal.md, "Flash" (it marks which are the
# owner's). Rule (owner): each must still look like something that could credibly be an explosion.
AMMO = {
    'Regular':    [],
    'Steel':      [('size', 1.10)],
    'Silver':     [('size', .85), ('colour', 271)],                                      # the plasma shotgun's flash (PSHOB0: hue 271)
    'Moonstone':  [('size', .65), ('rim_tint', dict(turn=-14, lift=.05, chroma=.8))],
    'Dwemer':     [('size', 1.30), ('core', dict(lift=.20, chroma=.3)), ('fire', dict(rim=50, lift=-.04, pale=.75)),
                   ('light', dict(hue=50, strength=.3))],              # dusty orange
    'Adamantium': [('lance', {}), ('core', dict(lift=.20, chroma=.43)), ('fire', dict(rim=92, core=96, lift=.26, pale=.5)),
                   ('light', dict(hue=92, strength=.5))],              # pale gold with a lance: it punches through
    'Orichalcum': [('size', 1.20), ('core', dict(lift=-.04, chroma=3)), ('fire', dict(rim=28, core=142, lift=-.16, reach=1.6)),
                   ('light', dict(hue=93, strength=.8))],              # green heart, dark red edge, gold light on the gun
    'Mithril':    [('size', .70), ('fire', dict(rim=185))],
    'Ebony':      [('size', 1.40), ('fire', dict(rim=305, lift=-.06))],
    'Daedric':    [('size', 1.50), ('rim_tint', dict(turn=-6, lift=-.20, chroma=.85))],
}
# Owner's limits on single guns, in % (MinFlashPercent, MaxFlashPercent). They rescale the gun's flash sizes in a straight line:
# the smallest ammo size becomes the min, the biggest the max, and 100% stays 100%.
FLASH_LIMITS = {
    'RLTrigun': dict(max=120), 'RLAntiMaterielRifle': dict(max=100), 'RLAutocannon': dict(max=125),
    'RLBulletstormChaingun': dict(max=130), 'RLBulletstormRifle': dict(max=130), 'RLBurstCannonChaingun': dict(min=80),
    'RLDeathsGaze': dict(max=125), 'RLDemolitionAmmoHandcannon': dict(max=130), 'RLConquerorShotgun': dict(max=130),
    'RLGatlingGun': dict(max=120), 'RLHeavyHuntingShotgun': dict(max=125), 'RLHighPowerHandcannon': dict(max=125),
    'RLHighPowerVanguardRifle': dict(max=130), 'RLMarksmanRifle': dict(max=100), 'RLRCP90': dict(min=100, max=100),
    'RLSpeedloaderPistol': dict(max=120), 'RLChaingun': dict(min=100, max=100), 'RLDemolitionAmmoChaingun': dict(min=100, max=100),
    'RLQuadShotgun': dict(min=100),
}
# Owner's tags on single guns.
# UseLightColors: the dark ammos keep their colours but not their darkening, so the flash is as light as the gun's regular one.
USE_LIGHT_COLORS = {'RLHighPowerVanguardRifle', 'RLHighPowerMarksmanRifle', 'RLMarksmanRifle', 'RLAssaultRifleBattleRifle', 'RLSniperRifle', 'RLStealthRifle',
                    'RLStormCombatPistol', 'RLStormMarksmanPistol', 'RLStormPistol'}
# ColoursOf: this ammo takes another ammo's flash colours on this gun, and keeps its own size.
COLOURS_OF = {gun: {'Orichalcum': 'Mithril'} for gun in ('RLMarksmanRifle', 'RLAssaultRifleBattleRifle', 'RLSniperRifle')}
# DrawnAs: this ammo has another ammo's whole flash on this gun. RLWidowmakerSMG's colours break up into specks.
DRAWN_AS = {'RLWidowmakerSMG': dict.fromkeys(('Dwemer', 'Adamantium', 'Orichalcum', 'Mithril'), 'Steel')}
# Firing frame -> the frame of the same gun drawn in its place and how many px further down, for every ammo but Regular (owner).
# RLJudgeOfTheDead's third frame is scattered embers, which don't take colour or size well; it sits 14 px below the second, the gun's kick.
SWAP_FRAME = {'JOTDD0': ('JOTDC0', 14)}
DARK_AMMO = {'Orichalcum', 'Ebony', 'Daedric'}
NO_LANCE = {'RLRCP90'}             # its flash leaves both sides, so there is no one place for a lance
_SIZES = [arg for recipe in AMMO.values() for step, arg in recipe if step == 'size']
# Tried on 2026-12-09. Painted sparks and speckles were dropped: a shot lasts a frame or two, so they read as noise.
TRIED = {
    'green_flat':  [('size', 1.20), ('colour', 'green')],            # 2026-12-13: one hue all through reads as slime, not fire
    'teal_flat':   [('size', .70), ('colour', 185)],
    'violet_flat': [('size', 1.40), ('colour', 'violet')],
    'silver_tint':    [('rim_tint', dict(turn=-16, lift=-.02, chroma=.85))],
    'silver_speckle': [('speckles', dict(hue=255, share=.05, L=.82, chroma=.10))],
    'silver_sparks':  [('sparks', dict())],
}


def gun_size(size, gun):
    """An ammo's flash size on this gun, after the gun's FLASH_LIMITS."""
    end, name = (max(_SIZES), 'max') if size > 1 else (min(_SIZES), 'min')
    limit = FLASH_LIMITS.get(gun, {}).get(name)
    return size if limit is None or size == 1 else 1 + (size - 1) * (limit / 100 - 1) / (end - 1)


def tags(gun):
    """The owner's tags on this gun, in words, for the review page."""
    return [f'Flash {end} {pct}%' for end, pct in FLASH_LIMITS.get(gun, {}).items()] \
        + ['Light colours'] * (gun in USE_LIGHT_COLORS) + ['No lance'] * (gun in NO_LANCE) \
        + [f'{a} in {b} colours' for a, b in COLOURS_OF.get(gun, {}).items()] + [f'{a} drawn as {b}' for a, b in DRAWN_AS.get(gun, {}).items()]


def recipe(ammo, gun=None):
    """An ammo's steps on this gun, after the gun's limits and tags."""
    ammo = DRAWN_AS.get(gun, {}).get(ammo, ammo)
    steps = AMMO.get(ammo) or TRIED.get(ammo) or []
    colours = COLOURS_OF.get(gun, {}).get(ammo)
    if colours: steps = [s for s in steps if s[0] == 'size'] + [s for s in AMMO[colours] if s[0] != 'size']
    if gun in NO_LANCE: steps = [(step, arg) for step, arg in steps if step != 'lance']
    if gun in USE_LIGHT_COLORS and ammo in DARK_AMMO:
        steps = [(step, {**arg, 'lift': max(arg['lift'], 0)} if isinstance(arg, dict) and 'lift' in arg else arg) for step, arg in steps]
    return [(step, gun_size(arg, gun) if step == 'size' else arg) for step, arg in steps]


def rim_weight(rgba, ref):
    """0..1 per flash pixel of rgba: 1 at the darkest band of `ref` (the frame's own flash), 0 at its core lightness."""
    m = rgba[..., 3] > 0; w = np.zeros(m.shape)
    rm = ref[..., 3] > 0
    if not m.any() or not rm.any(): return w
    Lr = I.lightness(ref[rm][:, :3]); lo, hi = np.percentile(Lr, 10), np.percentile(Lr, 85)
    L = I.lightness(rgba[m][:, :3])
    t = np.clip((hi - L) / max(hi - lo, 1e-6), 0, 1); w[m] = t * t * (3 - 2 * t)
    return w


def rim_tint(flash, ref, turn, lift=0.0, chroma=1.0):
    m = flash[..., 3] > 0
    if not m.any(): return flash
    w = rim_weight(flash, ref)[m]
    Lab = C.lab(I.to_linear(flash[m][:, :3]))
    Cc = np.hypot(Lab[:, 1], Lab[:, 2]); h = np.arctan2(Lab[:, 2], Lab[:, 1]) + np.radians(turn) * w
    Cc = Cc * (1 + (chroma - 1) * w)
    out = flash.copy()
    out[m, :3] = I.to_srgb8(C.fit_gamut(np.stack([Lab[:, 0] + lift * w, Cc * np.cos(h), Cc * np.sin(h)], 1)))
    return out


def lance(flash, gun, share=.035, aspect=3, width=(3, 6), tallest=17):
    """Add a jet that tapers to a point at the flash's far end, on its middle line: straight up, or away from the gun on guns
    drawn at an angle. Its area is about `share` of the flash's and it is `aspect` times as tall as wide, within the limits (px;
    the height counts from the flash's end and is a whole number). It takes the flash's own colours, hottest in the middle."""
    m = I.biggest_piece(flash[..., 3] > 0)                           # not stray bits of hand or gun outline
    if not m.any(): return flash
    ys, xs = np.nonzero(m); L = I.lightness(flash[m][:, :3])
    cy, cx = ys[L >= np.percentile(L, 85)].mean(), xs.mean()         # it starts inside the bright core
    dy, dx = -1.0, 0.0
    gy, gx = np.nonzero(gun & I.grow(m, 2))
    if len(gy):
        vy, vx = ys.mean() - gy.mean(), xs.mean() - gx.mean(); n = np.hypot(vy, vx)
        if n > 1 and abs(np.degrees(np.arctan2(vx, -vy))) > 25: dy, dx = vy / n, vx / n
    along = lambda y, x: (y - cy) * dy + (x - cx) * dx
    across = lambda y, x: np.abs((y - cy) * dx - (x - cx) * dy)
    mid = across(ys, xs) <= 2
    end = np.percentile(along(ys, xs)[mid], 90) if mid.any() else along(ys, xs).max()
    wide = np.clip(np.sqrt(2 * share * len(ys) / aspect), *width); tall = round(min(wide * aspect, tallest))

    Y, X = np.mgrid[:m.shape[0], :m.shape[1]]
    t = (along(Y, X) - end) / tall; up = np.clip(t, 0, 1)            # 0 at the flash's end, 1 at the tip
    half = np.maximum(wide / 2 * np.where(t < 0, 1 + .9 * np.clip(-1.5 * t, 0, 1), (1 - up) ** .8), .5)      # widens into the core
    side = across(Y, X) / half
    heat = np.clip(.98 - .64 * np.clip(side, 0, 1) ** 2 - .47 * up ** 1.5, 0, 1)
    colour = flash[m][:, :3][np.argsort(L)][(heat * (len(L) - 1)).astype(int)]
    draw = (along(Y, X) >= 0) & (t <= 1) & (side <= 1) & ~gun
    draw &= (flash[..., 3] == 0) | (I.lightness(colour) > I.lightness(flash[..., :3]))
    out = flash.copy(); out[draw, :3] = colour[draw]; out[draw, 3] = 255
    return out


def fire(flash, ref, rim, core=95, lift=0.0, reach=.5, pale=0.0):
    """Hue by heat: the hot middle keeps a warm fire hue (`core`), turning to `rim` at the dark edge the short way round, so a
    coloured flash still reads as burning. `reach`: how far the fire hue spreads toward the edge (higher = further).
    Lightness is kept, apart from `lift` at the rim. `pale`: share of the colour drained at the rim."""
    m = flash[..., 3] > 0
    if not m.any(): return flash
    w = rim_weight(flash, ref)[m] ** reach
    Lab = C.lab(I.to_linear(flash[m][:, :3])); Cc = np.hypot(Lab[:, 1], Lab[:, 2])
    h = np.radians(core + ((rim - core + 180) % 360 - 180) * w); Cc = Cc * (1 - pale * w)
    out = flash.copy()
    out[m, :3] = I.to_srgb8(C.fit_gamut(np.stack([Lab[:, 0] + lift * w, Cc * np.cos(h), Cc * np.sin(h)], 1)))
    return out


def red_only(halo, fn):
    """Apply a flash step to the red flame in the halo layer; its gold light on the barrel stays gold."""
    out = halo.copy(); red = halo.copy(); m = halo[..., 3] > 0
    if not m.any(): return out
    Lab = C.lab(I.to_linear(halo[m][:, :3])); keep = np.degrees(np.arctan2(Lab[:, 2], Lab[:, 1])) < 45
    m[m] = keep; red[~m, 3] = 0; out[m] = fn(red)[m]
    return out


def hot_core(flash, ref, lift, chroma):
    m = flash[..., 3] > 0
    if not m.any(): return flash
    w = 1 - rim_weight(flash, ref)[m]
    Lab = C.lab(I.to_linear(flash[m][:, :3])); Lab[:, 0] = np.minimum(Lab[:, 0] + lift * w, 1)
    Lab[:, 1:] *= (1 + (chroma - 1) * w)[:, None]
    out = flash.copy(); out[m, :3] = I.to_srgb8(C.fit_gamut(Lab))
    return out


def gun_light(d, hue, strength=1.0):
    """-> the change layer (the shot's light on the gun) turned to `hue`, its chroma scaled by `strength`, its lightness kept."""
    change = C.recolour(d, d.flash, hue)[2]; m = d.labels['light']
    if strength == 1 or not m.any(): return change
    gun = I.to_linear(d.gun[m][:, :3]); G = C.lab(gun); dl = C.lab(np.clip(gun + change[m], 0, 1)) - G
    dl[:, 1:] *= strength; change[m] = C.fit_gamut(G + dl) - gun
    return change


def speckles(flash, hue, share, L, chroma, seed=1):
    """Recolour about `share` of the flash pixels (not the white core) to a spark of the given OKLab hue, lightness and chroma.
    Sparks are single pixels with a dimmer pixel beside some of them, so they read as grains, not noise."""
    m = flash[..., 3] > 0
    if not m.any(): return flash
    rng = np.random.default_rng(seed)
    Lf = I.lightness(flash[..., :3]); cand = m & (Lf < .9)
    pick = cand & (rng.random(m.shape) < share)
    out = flash.copy(); r = np.radians(hue)
    spark = I.to_srgb8(C.fit_gamut(np.array([[L, chroma * np.cos(r), chroma * np.sin(r)]])))[0]
    dim = I.to_srgb8(C.fit_gamut(np.array([[L * .8, chroma * .8 * np.cos(r), chroma * .8 * np.sin(r)]])))[0]
    nb = I.shift(pick[..., None].astype(np.uint8), 0, 1)[..., 0].astype(bool) & cand & ~pick & (rng.random(m.shape) < .5)
    out[nb, :3] = dim; out[pick, :3] = spark
    return out


def sparks(flash, gun, count=8, length=(5, 10), hue=250, head=(.97, .05), tail=(.70, .15), seed=3):
    """Streak sparks along the flash's outer edge, pointing away from the flash's white core.
    Each streak: a bright head on the outside (the head and the pixel behind it at full strength), then a tail that fades out
    back toward the flame, blending into the flame colour inside it and turning transparent outside it.
    head/tail: (OKLab lightness, chroma) at the outer end and at the inner end."""
    m = flash[..., 3] > 0
    if m.sum() < 30: return flash
    rng = np.random.default_rng(seed); H, W = m.shape
    Lf = I.lightness(flash[..., :3])
    ys, xs = np.nonzero(m & (Lf >= np.percentile(Lf[m], 90)))
    oy, ox = ys.mean(), xs.mean()                                    # the white core: sparks fly away from it
    edge = m & I.grow(~m, 1) & ~I.grow(gun, 3)
    ey, ex = np.nonzero(edge)
    if len(ey) == 0: return flash
    order = rng.permutation(len(ey)); picked = []
    for i in order:                                                  # spread out: at least 6 px apart
        if all((ey[i] - py) ** 2 + (ex[i] - px) ** 2 >= 36 for py, px in picked): picked.append((ey[i], ex[i]))
        if len(picked) >= count: break
    out = flash.copy().astype(float); r = np.radians(hue)
    def col(L, Ch): return I.to_linear(I.to_srgb8(C.fit_gamut(np.array([[L, Ch * np.cos(r), Ch * np.sin(r)]]))))[0]
    for py, px in picked:
        ang = np.arctan2(py - oy, px - ox) + rng.uniform(-.3, .3); dy, dx = np.sin(ang), np.cos(ang)
        n = int(rng.integers(length[0], length[1] + 1)); bright = rng.uniform(.75, 1.0)
        hy, hx = py + dy * rng.uniform(2, 5), px + dx * rng.uniform(2, 5)          # the head flies just past the edge
        done = set(); pts = []
        for t in range(n):                                            # t = 0 head ... n-1 end of tail
            y, x = int(round(hy - dy * t)), int(round(hx - dx * t))
            if not (0 <= y < H and 0 <= x < W) or (y, x) in done: continue
            done.add((y, x)); f = t / max(n - 1, 1); pts.append((y, x, t, f))
        # the head is two pixels wide: one beside it, across the direction of flight, at half strength
        side = [(int(round(hy + dx * k)), int(round(hx - dy * k)), 0, 0.0, .5) for k in (1,)]
        for y, x, t, f, *w in [p + (1.0,) for p in pts] + side:
            if not (0 <= y < H and 0 <= x < W): continue
            a = bright * w[0] * (1.0 if t <= 1 else (1 - f) ** 1.5)          # strength: full at the head, fading along the tail
            c = col(head[0] + (tail[0] - head[0]) * f, head[1] + (tail[1] - head[1]) * f)
            if out[y, x, 3] > 0:                                       # over flame: mix into it
                under = I.to_linear(out[y, x, :3].astype(np.uint8)[None])[0]
                out[y, x, :3] = I.to_srgb8((under * (1 - a) + c * a)[None])[0]
            else:                                                     # outside the flame: see-through tail
                out[y, x, :3] = I.to_srgb8(c[None])[0]; out[y, x, 3] = 255 * a
    return np.clip(out, 0, 255).astype(np.uint8)


def draw(decomps, frame, ammo, gun, metal=None):
    """-> one firing frame of a gun with this ammo, after SWAP_FRAME. `decomps`: the gun's frame name -> Decomp."""
    if ammo == 'Regular' or frame not in SWAP_FRAME: return apply(decomps[frame], ammo, gun, metal)
    other, down = SWAP_FRAME[frame]; out = I.shift(apply(decomps[other], ammo, gun, metal), down, 0)
    out[np.nonzero(decomps[other].gun[..., 3])[0].max() + 1:] = 0    # what moves below the sprite's bottom is off the screen
    return out


def apply(d, ammo, gun=None, metal=None):
    """-> the frame drawn with this ammo's flash. `gun`: its name, for its limits and tags. `metal`: draw the gun itself in
    this Daggerfall metal (gun_metal.py) instead of its own."""
    flash, halo, change, kept = d.flash, d.halo, d.change, 1.0
    for step, arg in recipe(ammo, gun):
        if step == 'size': flash, kept = R.resize_flash(d, arg)
        elif step == 'lance': flash = lance(flash, (d.gun[..., 3] > 0) & ~(flash[..., 3] > 0), **arg)
        elif step == 'colour': flash, halo, change = C.recolour(d, flash, arg)
        elif step in ('rim_tint', 'fire'):
            fn = lambda x, f=globals()[step], a=arg: f(x, d.flash, **a)
            flash, halo = fn(flash), red_only(halo, fn)
            if step == 'fire': change = gun_light(d, arg['rim'])
        elif step == 'light': change = gun_light(d, **arg)
        elif step == 'core': flash = hot_core(flash, d.flash, **arg)
        elif step == 'speckles': flash = speckles(flash, **arg)
        elif step == 'sparks': flash = sparks(flash, d.gun[..., 3] > 0, **arg)
    if metal:
        lit = min(kept, 1.0) * change
        d, change = replace(d, gun=M.lit_gun(d, lit, metal)), np.zeros_like(change)
    return C.rebuild(d, min(kept, 1.0), flash, halo, change)
