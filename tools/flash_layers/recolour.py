"""Recolour the flash of a Decomp (owner, 2026-12-09): ammo can change the flash colour as well as its size.

Everything happens in OKLab, so lightness is kept exactly: the white core stays white-hot, the dim rim stays dim, and only the
colour turns. Three layers are recoloured, each from its own pixels (decompose.py decides which pixels are which):
  - flash: each pixel's hue is turned so the flash's main hue lands on the target; the spread of hues around the main one
    (DRLA flames run red -> orange -> yellow) is kept at `spread` of its width, so the flame keeps some of its banding.
  - halo (gold light on RLShotgun's barrel): the same turn. It is still never resized.
  - glow (the light the shot throws on the gun): only the shot's change is turned, not the gun under it, so metal and wood
    keep their own colour and just catch light of the new colour.
Colours a screen cannot show (bright saturated blue, for example) keep their lightness and lose chroma until they fit.

Presets are OKLab hue angles. 'white' keeps the hue and drains most of the colour (a hotter, whiter flash)."""
import numpy as np
import imgops as I

PRESETS = {             # OKLab hue (degrees) the flash's main hue is turned to; None = keep the original
    'original': None,
    'amber': 70.0,
    'green': 142.0,
    'cyan': 200.0,
    'blue': 262.0,
    'violet': 305.0,
    'white': 'white',
}

_M1i = np.linalg.inv(I._M1)
_M2i = np.linalg.inv(I._M2)


def lab(lin):
    return np.cbrt(np.maximum(lin, 0) @ I._M1.T) @ I._M2.T


def lin_of(L):
    return (L @ _M2i.T) ** 3 @ _M1i.T


def fit_gamut(Lab, iters=14):
    """Lower chroma (hue and lightness kept) until the colour fits in linear RGB 0..1. -> linear RGB."""
    out = lin_of(Lab)
    bad = ((out < -1e-6) | (out > 1 + 1e-6)).any(-1)
    if not bad.any(): return np.clip(out, 0, 1)
    L, ab = Lab[bad, :1], Lab[bad, 1:]
    lo, hi = np.zeros(len(L)), np.ones(len(L))
    for _ in range(iters):
        mid = (lo + hi) / 2
        t = lin_of(np.concatenate([L, ab * mid[:, None]], 1))
        ok = ((t >= -1e-6) & (t <= 1 + 1e-6)).all(-1)
        lo, hi = np.where(ok, mid, lo), np.where(ok, hi, mid)
    out[bad] = lin_of(np.concatenate([L, ab * lo[:, None]], 1))
    return np.clip(out, 0, 1)


def main_hue(Lab):
    """Chroma-weighted mean hue (degrees) of OKLab pixels."""
    a, b = Lab[:, 1], Lab[:, 2]
    return float(np.degrees(np.arctan2(b.sum(), a.sum())))


def turn(Lab, centre, target, spread):
    """Each pixel's hue moved so `centre` lands on `target`; distance from centre scaled by `spread`."""
    C = np.hypot(Lab[:, 1], Lab[:, 2]); h = np.degrees(np.arctan2(Lab[:, 2], Lab[:, 1]))
    off = (h - centre + 180) % 360 - 180
    nh = np.radians(target + spread * off)
    return np.stack([Lab[:, 0], C * np.cos(nh), C * np.sin(nh)], 1)


def recolour_layer(rgba, centre, target, spread, white):
    m = rgba[..., 3] > 0
    if not m.any(): return rgba.copy()
    Lab = lab(I.to_linear(rgba[m][:, :3]))
    if white is not None: Lab = Lab * np.array([1, white, white])
    elif target is not None: Lab = turn(Lab, centre, target, spread)
    out = rgba.copy(); out[m, :3] = I.to_srgb8(fit_gamut(Lab))
    return out


def recolour(d, flash, preset='original', spread=.5, white=.15):
    """-> (flash RGBA, halo RGBA, change HxWx3 linear) recoloured. `flash` is the (possibly resized) flash layer.
    The main hue is measured on the Decomp's own flash (plus halo), so every size of one frame turns by the same amount."""
    target = PRESETS[preset] if isinstance(preset, str) else preset
    wh = white if target == 'white' else None
    if target is None or target == 'white': target_h = None
    else: target_h = target
    src = np.concatenate([d.flash[d.flash[..., 3] > 0][:, :3], d.halo[d.halo[..., 3] > 0][:, :3]])
    if target is None or len(src) == 0: return flash.copy(), d.halo.copy(), d.change.copy()
    centre = main_hue(lab(I.to_linear(src)))
    fl = recolour_layer(flash, centre, target_h, spread, wh)
    ha = recolour_layer(d.halo, centre, target_h, spread, wh)
    ch = d.change.copy(); L = d.labels['light']
    if L.any():
        g = I.to_linear(d.gun[L][:, :3]); lit = np.clip(g + d.change[L], 0, 1)
        G, Lt = lab(g), lab(lit); dl = Lt - G
        if wh is not None: dl = dl * np.array([1, wh, wh])
        else:
            # the shot's light is the change in a, b: turn that vector by the flash's turn
            r = np.radians(target_h - centre); c, s = np.cos(r), np.sin(r)
            dl = np.stack([dl[:, 0], c * dl[:, 1] - s * dl[:, 2], s * dl[:, 1] + c * dl[:, 2]], 1)
        ch[L] = fit_gamut(G + dl) - g
    return fl, ha, ch


def rebuild(d, light_scale, flash, halo, change):
    """decompose.rebuild with recoloured halo and glow."""
    out = d.gun.copy(); L = d.labels['light']
    if L.any(): out[L, :3] = I.to_srgb8(I.to_linear(d.gun[L][:, :3]) + light_scale * change[L])
    m = flash[..., 3] > 0; out[m] = flash[m]
    h = halo[..., 3] > 0; out[h] = halo[h]
    return out
