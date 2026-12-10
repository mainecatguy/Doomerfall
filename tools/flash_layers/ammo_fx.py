"""Ammo flash effects (owner experiment, 2026-12-09). Each ammo is a small recipe of steps applied to a Decomp's flash.
Steps only read the layers decompose.py made; they never relabel pixels.

  size      resize.resize_flash (the glow fades with the kept share, as everywhere else)
  rim_tint  turn the hue of the flash's outer (darker) band, fading to nothing toward the white core. Optionally lift its
            lightness and drain some chroma (pinker = lighter and softer than red).
  speckles  scatter a few small coloured sparks over the flash, like powder burning (fixed seed per frame, so a sheet is stable;
            a game would reseed each shot)

The rim is measured on each pixel's OKLab lightness relative to the frame's own flash: the darkest flash pixels get the full
effect, pixels at the core's lightness get none."""
import numpy as np
import imgops as I
import resize as R
import recolour as C

AMMO = {
    'iron':   [],
    'steel':  [('size', 1.10)],
    'silver_tint':    [('rim_tint', dict(turn=-16, lift=-.02, chroma=.85))],
    'silver_speckle': [('speckles', dict(hue=255, share=.05, L=.82, chroma=.10))],
    'silver':         [('rim_tint', dict(turn=-16, lift=-.02, chroma=.85)), ('speckles', dict(hue=255, share=.05, L=.82, chroma=.10))],
    'elvish': [('size', .65), ('rim_tint', dict(turn=-14, lift=.05, chroma=.8))],
}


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


def apply(d, ammo):
    """-> the frame drawn with this ammo's flash."""
    import decompose as D
    flash, kept = d.flash, 1.0
    for step, arg in AMMO[ammo]:
        if step == 'size': flash, kept = R.resize_flash(d, arg)
        elif step == 'rim_tint': flash = rim_tint(flash, d.flash, **arg)
        elif step == 'speckles': flash = speckles(flash, **arg)
    return D.rebuild(d, min(kept, 1.0), flash)
