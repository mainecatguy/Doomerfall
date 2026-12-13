"""Resize the flash layer of a Decomp (owner, 2026-12-08). Smaller flashes for weaker ammo, larger (e.g. 120%) for stronger.

resize_flash(d, s): each pixel at distance r from the gun shows what the original flash had at distance r / s, on the same line
from that pixel's nearest gun point. So:
  - every band (dim red rim, bright middle, white core) shrinks or grows by the same share: thin bands are not wiped out;
  - a flash that wraps around the gun or leaves it in two places (RLSniperRifle) resizes toward its own part of the gun;
  - nearest-pixel sampling, so pixel-art edges stay pixel art.
The glow is not resized: pass the returned kept share (capped at 1) to decompose.rebuild as light_scale, so it fades with the flash.
The halo is never touched (rebuild draws it unchanged).

Tried and dropped: peeling a fixed number of px off the outer edge. Thin bands vanished (the combat shotgun lost its white core at
4 px), and a single shared muzzle point put wrap-around flashes behind the gun.

Distances start at the visible gun, not the whole gun: RLChaingun's flash is drawn over its barrels, and measuring from the hidden
outline lost its white core at every size but 100%.

band_balance is the self-check: 1.0 = all bands kept the same share; 0 = a band vanished."""
import numpy as np
import imgops as I


def nearest_gun_point(query, gun, chunk=2048):
    """For each query pixel, the nearest gun-outline pixel (exact Euclidean). -> ys, xs, ny, nx over the query pixels."""
    ys, xs = np.nonzero(query)
    ey, ex = np.nonzero(gun & I.grow(~gun, 1))
    e = np.stack([ey, ex], 1).astype(float)
    ny, nx = np.empty(len(ys), int), np.empty(len(ys), int)
    for i in range(0, len(ys), chunk):
        p = np.stack([ys[i:i + chunk], xs[i:i + chunk]], 1).astype(float)
        j = ((p[:, None, :] - e[None, :, :]) ** 2).sum(-1).argmin(1)
        ny[i:i + chunk], nx[i:i + chunk] = ey[j], ex[j]
    return ys, xs, ny, nx


def resize_map(d, s):
    """The resize as a lookup: (dst_y, dst_x, src_y, src_x) for every destination pixel that samples inside the frame.
    It depends only on the gun outline, the flash's box and s, so a game can compute it once per frame and size and reuse it."""
    fm = d.flash[..., 3] > 0; gun = (d.gun[..., 3] > 0) & ~fm     # only the gun you can see: RLChaingun's flash covers part of it
    H, W = fm.shape
    fy, fx = np.nonzero(fm); g = int(np.ceil(max(np.ptp(fy), np.ptp(fx)) * max(s - 1, 0))) + 1
    box = np.zeros_like(fm); box[max(fy.min() - g, 0):fy.max() + g + 1, max(fx.min() - g, 0):fx.max() + g + 1] = True
    ys, xs, ny, nx = nearest_gun_point(box & ~gun, gun)
    sy = np.rint(ny + (ys - ny) / s).astype(int); sx = np.rint(nx + (xs - nx) / s).astype(int)
    ok = (sy >= 0) & (sy < H) & (sx >= 0) & (sx < W)
    return ys[ok], xs[ok], sy[ok], sx[ok]


def resize_flash(d, s):
    """-> (new flash RGBA, kept: new flash area / old flash area)."""
    fm = d.flash[..., 3] > 0
    if s == 1 or not fm.any() or not (d.gun[..., 3] > 0).any(): return d.flash.copy(), 1.0
    dy, dx, sy, sx = resize_map(d, s)
    out = np.zeros_like(d.flash); out[dy, dx] = d.flash[sy, sx]
    return out, (out[..., 3] > 0).sum() / fm.sum()


def band_balance(before, after):
    """Worst band's kept share / overall kept share. Bands = the original flash split in three by OKLab lightness.
    nan when the frame has no flash (ammo-belt overlays, recoil poses): nothing to judge."""
    fb, fa = before[..., 3] > 0, after[..., 3] > 0
    if not fb.any(): return float('nan')
    if not fa.any(): return 0.0
    Lb, La = I.lightness(before[..., :3]), I.lightness(after[..., :3])
    cuts = np.percentile(Lb[fb], [33.3, 66.7])
    total = fa.sum() / fb.sum(); worst = 9.0
    for k in range(3):
        nb = (fb & (np.digitize(Lb, cuts) == k)).sum()
        if nb < 10: continue
        worst = min(worst, (fa & (np.digitize(La, cuts) == k)).sum() / nb / total)
    return float(worst)
