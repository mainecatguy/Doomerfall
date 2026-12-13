"""Firing-frame decomposition: the one place that decides what is gun, glow, flash and halo (owner, 2026-12-08).
Everything that changes the flash (resize, recolour, off-gassing) takes a Decomp and never re-derives these labels.
Settings are arguments (Settings), never module globals.

THE MODEL. A DRLA firing frame F is one of three kinds:

  OVERLAY  F is only the flash; the game draws it on top of the gun (RLShotgun SHTFA0 over PKSGA0).
           gun   = the pre-shot frame P as it is (plus gun parts the flash sprite redraws, e.g. barrel tips)
           halo  = gold flash on the barrel, left alone at every flash size (find_halo)
           flash = the rest of F
  BAKED    F is the gun with the flash painted in. P moved by one whole-gun shift (recoil) = Pa. Each drawn pixel is one of:
           gun       Pa unchanged by the shot (or a gun-outline pixel just outside Pa, or a part the artist redrew)
           light     inside Pa's outline and changed by the shot: the glow. Stored as a signed change in linear RGB.
                     It fades (scaled), it never shrinks (owner: "the glow piece would just have less intensity").
           flash     outside Pa's outline: the flame. This is what resize.py shrinks or grows.
  REDRAWN  P cannot explain F (a recoil pose drawn anew, RLMarksmanRifle MRKRC0): F is its own gun; flash = non-gun colours.

  rebuild(d, light_scale, flash): gun, then gun + light_scale * change on the glow pixels, then flash, then halo.
  light_scale = 1 with the Decomp's own flash gives F back exactly (checks() measures this).

HOW THE PRE-SHOT IS FOUND. sprites.firing_pairs gives the sequence's nearest non-firing frame; pick_pre replaces it with the normal
frame of the same sprite set that has the most identical pixels after its best whole shift, unless nothing matches (overlays)."""
from dataclasses import dataclass, field
import numpy as np
from PIL import Image, ImageDraw
import imgops as I
import sprites as S
import recolour as C


# [NotFlash] hints (owner): firing frame -> outline (x, y on the sprite canvas) of its gun and hand, never flash.
# For single frames that draw the gun where no other frame has it, where the general rules mistake its edges for flash.
# The outline alone decides: inside it the frame is its own gun, light and all, and everything else it draws is flash.
_BELOW = lambda y: [(640, y), (640, 480), (0, 480), (0, y)]          # the whole canvas from row y down
NOT_FLASH = {
    'HUNTC0': [(360, 231), (361, 234), (364, 237), (367, 240), (371, 244), (374, 247), (377, 249), (379, 252), (381, 255), (382, 257), *_BELOW(258),
               (337, 257), (339, 254), (341, 251), (343, 248), (346, 244), (350, 241), (353, 238), (356, 235), (358, 231)],
    'MMAXB0': [(358, 200), (362, 204), (365, 209), (366, 215), (367, 223), (371, 226), (373, 232), (374, 238), (374, 246), *_BELOW(247),
               (342, 246), (342, 236), (344, 232), (346, 226), (350, 223), (351, 215), (352, 209), (354, 204)],
    'RCP9C0': [(352, 209), (368, 209), (370, 214), (371, 228), (377, 234), (381, 240), *_BELOW(241),
               (340, 239), (342, 235), (346, 231), (349, 229), (349, 216), (352, 215)],
    'GCBPD0': [(350, 214), (369, 214), (373, 229), *_BELOW(230), (347, 229)],
    'GCBPE0': [(350, 215), (370, 215), (372, 233), *_BELOW(236), (348, 233)],
    'QCPSB0': [(357, 229), (362, 229), (366, 232), (368, 236), (369, 240), (370, 242), (371, 243), *_BELOW(244), (348, 243), (349, 242), (350, 240),
               (351, 235), (354, 231)],
    'STELB0': [(359, 203), (361, 206), (363, 209), (364, 213), *_BELOW(214), (353, 213), (354, 210), (356, 206)],
    'STELC0': [(358, 208), (360, 208), (363, 211), (365, 215), (365, 219), *_BELOW(220), (353, 219), (353, 217), (355, 213), (357, 210)],
}

# [LitGun] hints (owner): NOT_FLASH frame whose gun and hand are painted over with the flash's light -> (down, right) px that put
# the pre-shot frame on them. Each pixel keeps its own lightness; its colour becomes the pre-shot's, and the difference is light.
LIT_GUN = {'GCBPD0': (1, -2), 'GCBPE0': (1, -1)}


@dataclass
class Settings:
    align_reach: int = 12         # px searched each way for the whole-gun shift (standard guns move 1-9 px down on firing)
    min_coverage: float = .5      # baked if the firing frame draws over at least this share of the shifted pre-shot gun
                                  # (measured on all guns: frames that redraw the gun cover .8-1.0, flash-only sprites under .25)
    match_dl: float = .06         # OKLab L: "kept the lightness" / "darker than the pre-shot"
    light_min8: int = 6           # sRGB 0-255: a change smaller than this on every channel is noise, not glow
    edge_reach: int = 2           # px outside the shifted outline that can still be gun outline
    edge_max_L: float = .45       # gun outline pixels are dark (OKLab L below this)
    overlay_gun_sat: float = .35  # overlay pixels in gun colours, darker than edge_max_L, less saturated than this, are gun parts
    overlay_grey_sat: float = .2  # overlay pixels in gun colours this grey (and not white-hot) are gun parts too (barrel rims)
    overlay_grey_max_L: float = .85
    flame_sat: float = .8         # vivid flame: HSV saturation above this and some channel above flame_min8
    flame_min8: int = 150
    flame_min_share: float = .05  # an overlay with less vivid flame than this share is gun parts, not a flash (flashes: .2-.64)
    redrawn_sat: float = .1       # a darker pixel that gained more saturation than this is coloured light, not a redrawn part
    max_unexplained: float = .12  # above this share of F unexplained by the pre-shot, the frame is REDRAWN
    halo_guns: tuple = ('RLShotgun',)   # guns whose overlay has a gold halo on the barrel, left alone at every flash size.
                                        # A named list: the general gold rule also caught flame rays (RLBurstCannonChaingun).
    halo_hue: tuple = (15, 65)    # degrees: gold/orange; the red flame is near 0
    halo_min_sat: float = .3
    halo_max_share: float = .2    # a halo is at most this share of the overlay's flash pixels (RLShotgun: 10-11%)


@dataclass
class Decomp:
    kind: str                     # 'overlay', 'baked' or 'redrawn'
    match: float                  # coverage: share of the shifted pre-shot gun that the firing frame also draws
    gun: np.ndarray               # RGBA: the gun with no flash and no glow (what the game shows with no shot)
    change: np.ndarray            # HxWx3 linear RGB: the glow on the gun (signed), 0 elsewhere
    flash: np.ndarray             # RGBA: the flame (resizable)
    halo: np.ndarray              # RGBA: left alone at every flash size (empty unless an overlay has one)
    pre_aligned: np.ndarray       # RGBA: the pre-shot frame after the whole shift (overlay: P itself)
    labels: dict = field(default_factory=dict)   # name -> bool mask: gun, gun_edge, redrawn, light, flash, halo


def _lin(a): return I.to_linear(a[..., :3])


def align_whole(F, P, reach):
    """(sy, sx): the one shift of P that makes the most pixels identical to F. A per-block warp was tried first and bent barrels
    by up to 15 px, because near the muzzle the blocks are mostly flame."""
    ys, xs = np.nonzero((F[..., 3] > 0) | (P[..., 3] > 0))
    y0, x0 = max(ys.min() - reach, 0), max(xs.min() - reach, 0)
    box = np.s_[y0:ys.max() + reach + 1, x0:xs.max() + reach + 1]
    f, p = I.packed(F[box], 1 << 24), I.packed(P[box], 1 << 25)        # different fillers: empty never equals empty
    best = (-1, 0, 0)
    for sy in range(-reach, reach + 1):
        for sx in range(-reach, reach + 1):
            src, dst = I.shift_slices(f.shape, sy, sx)
            n = np.count_nonzero(f[dst] == p[src])
            if n > best[0]: best = (n, sy, sx)
    return best[1], best[2]


def pick_pre(F, candidates, reach=12, min_share=.3):
    """Name of the candidate frame (name -> RGBA) with the most pixels identical to F after its whole shift, or None if even the
    best matches under min_share of F (a flash-only overlay: nothing to choose by, so keep the sequence's pre-shot)."""
    best = (-1, None); of = F[..., 3] > 0
    for name, P in candidates.items():
        Q = I.shift(P, *align_whole(F, P, reach))
        n = (of & (Q[..., 3] > 0) & ~I.differs(F, Q, 1)).sum()
        if n > best[0]: best = (n, name)
    return best[1] if best[0] >= min_share * of.sum() else None


def frame_kind(F, Pa, s):
    """('baked' | 'overlay', coverage): does the firing frame redraw the gun? coverage = share of the shifted pre-shot's pixels
    that the firing frame also draws. (A lightness-match test was used first; it misread lit whole-gun frames such as
    RLHighPowerThompson TGUNC0 as overlays, and small sprites that happen to match as baked.)"""
    pa = Pa[..., 3] > 0
    cov = float(((F[..., 3] > 0) & pa).sum() / max(pa.sum(), 1))
    return ('baked' if cov >= s.min_coverage else 'overlay'), cov


def find_halo(F, flash_m, gun_m, s):
    """Gold flash pixels touching the gun, plus the gold pixels connected to them (RLShotgun's gold halo on the barrel).
    Only for guns in Settings.halo_guns. Empty if the gold region is too big to be a halo."""
    h = I.hue(F[..., :3])
    gold = flash_m & (h >= s.halo_hue[0]) & (h <= s.halo_hue[1]) & (I.saturation(F[..., :3]) > s.halo_min_sat)
    halo = I.flood(gold & I.grow(gun_m, 1), gold)
    return halo if halo.sum() <= s.halo_max_share * max(flash_m.sum(), 1) else np.zeros_like(halo)


def not_flash_area(frame, shape):
    """Mask of the frame's NOT_FLASH outline, or None without a hint."""
    if frame not in NOT_FLASH: return None
    im = Image.new('1', shape[::-1]); ImageDraw.Draw(im).polygon(NOT_FLASH[frame], fill=1, outline=1)
    return np.array(im)


def _layer(F, m): return np.where(m[..., None], F, 0).astype(np.uint8)


def unlit(F, own, P):
    """-> F's `own` pixels with the colour (OKLab a, b) of P, the same gun without the shot's light; where P draws nothing, its nearest."""
    ab, have = C.lab(I.to_linear(P[..., :3]))[..., 1:], P[..., 3] > 0
    while (own & ~have).any():
        for step in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            near = I.shift(have[..., None].astype(np.uint8), *step)[..., 0] > 0; new = near & ~have
            ab[new] = np.roll(ab, step, (0, 1))[new]; have |= new
    out = _layer(F, own); L = I.lightness(F[own][:, :3])
    out[own, :3] = I.to_srgb8(C.fit_gamut(np.column_stack([L, ab[own]])))
    return out


def redrawn_frame(F, Pa, match, own, lit_gun=None):
    """The frame is its own gun (the `own` pixels); everything else it draws is flash. lit_gun: the pre-shot frame placed on
    it by a LIT_GUN hint, to take the shot's light off the gun."""
    z = np.zeros_like(own); fm = (F[..., 3] > 0) & ~own
    gun = _layer(F, own) if lit_gun is None else unlit(F, own, lit_gun)
    light = z if lit_gun is None else own & I.differs(F, gun, 1)
    change = np.where(light[..., None], _lin(F) - _lin(gun), 0.0)
    return Decomp('redrawn', match, gun, change, _layer(F, fm), _layer(F, z), Pa,
                  dict(gun=own, gun_edge=z, redrawn=own, light=light, flash=fm, halo=z))


def decompose(F, P, gun_colours, s=Settings(), halo=False, not_flash=None, lit_gun=None):
    """F: firing frame, P: pre-shot frame (both RGBA on the same canvas), gun_colours: sprites.gun_colour_table(normal frames),
    halo: look for a gold halo (decompose_gun passes True for guns in s.halo_guns), not_flash: the frame's not_flash_area,
    lit_gun: its LIT_GUN shift."""
    drawn = F[..., 3] > 0
    z = np.zeros_like(drawn); no_change = np.zeros(F.shape[:2] + (3,))
    is_gun_colour = gun_colours[S.colour_key(F[..., :3])]
    LF = I.lightness(F[..., :3])
    sy, sx = align_whole(F, P, s.align_reach); Pa = I.shift(P, sy, sx)
    kind, match = frame_kind(F, Pa, s)
    if not_flash is not None:
        return redrawn_frame(F, Pa, match, drawn & not_flash, None if lit_gun is None else I.shift(P, *lit_gun))

    if kind == 'overlay':
        parts = drawn & is_gun_colour & (LF < s.edge_max_L) & (I.saturation(F[..., :3]) < s.overlay_gun_sat)
        parts |= drawn & is_gun_colour & (I.saturation(F[..., :3]) < s.overlay_grey_sat) & (LF < s.overlay_grey_max_L)
        parts |= drawn & (P[..., 3] > 0) & ~I.differs(F, P, s.light_min8)        # same as the gun under it
        flame = drawn & (I.saturation(F[..., :3]) > s.flame_sat) & (F[..., :3].max(-1) > s.flame_min8)
        if flame.sum() < s.flame_min_share * max(drawn.sum(), 1):
            parts = drawn.copy()          # no vivid flame: not a flash (RLHighPowerMinigun's ammo-belt sprites QMINI0-QMINK0: 0.4%)
        if halo:
            # RLShotgun's sprite paints the lit muzzle: the gold bead plus flame down the barrel's edges. Both sit on the gun, and
            # both are drawn unchanged at every flash size (resize only redraws flash off the gun, so the strip would vanish).
            halo = find_halo(F, drawn & ~parts, P[..., 3] > 0, s) | (drawn & ~parts & (P[..., 3] > 0))
        else: halo = z
        fm = drawn & ~parts & ~halo
        gun = P.copy(); gun[parts] = F[parts]
        return Decomp('overlay', match, gun, no_change, _layer(F, fm), _layer(F, halo), P,
                      dict(gun=(P[..., 3] > 0) | parts, gun_edge=parts, redrawn=z, light=z, flash=fm, halo=halo))

    inside = Pa[..., 3] > 0
    LPa = I.lightness(Pa[..., :3])
    gun_edge = drawn & I.grow(inside, s.edge_reach) & ~inside & is_gun_colour & (LF < s.edge_max_L)
    # redrawn parts (hand pose, spinning barrels): darker than Pa and still a plain gun colour. Light only brightens or recolours.
    redrawn = drawn & inside & (LPa - LF > s.match_dl) & is_gun_colour \
              & (I.saturation(F[..., :3]) <= I.saturation(Pa[..., :3]) + s.redrawn_sat)
    stray = drawn & ~inside & ~gun_edge & is_gun_colour & (LF < .3)            # gun outline that fell outside Pa
    if (redrawn.sum() + stray.sum()) > s.max_unexplained * max(drawn.sum(), 1):
        return redrawn_frame(F, Pa, match, drawn & is_gun_colour)

    flash_m = drawn & ~inside & ~gun_edge
    light = drawn & inside & I.differs(F, Pa, s.light_min8) & ~redrawn
    gun = Pa.copy(); gun[gun_edge | redrawn] = F[gun_edge | redrawn]
    change = np.where(light[..., None], _lin(F) - _lin(Pa), 0.0)
    return Decomp('baked', match, gun, change, _layer(F, flash_m), _layer(F, z), Pa,
                  dict(gun=(inside & ~light) | gun_edge, gun_edge=gun_edge, redrawn=redrawn, light=light, flash=flash_m, halo=z))


def rebuild(d, light_scale=1.0, flash=None, halo=True):
    """gun + light_scale * glow + flash (the Decomp's own unless another flash layer is given) + halo."""
    out = d.gun.copy()
    L = d.labels['light']
    if L.any(): out[L, :3] = I.to_srgb8(_lin(d.gun)[L] + light_scale * d.change[L])
    fl = d.flash if flash is None else flash
    m = fl[..., 3] > 0; out[m] = fl[m]
    if halo:
        h = d.halo[..., 3] > 0; out[h] = d.halo[h]
    return out


def checks(d, F, gun_colours):
    """Numbers that must be small if the decomposition is right (see check_all.FLAGS for the limits)."""
    drawn = F[..., 3] > 0
    err = np.abs(rebuild(d)[..., :3].astype(int) - F[..., :3].astype(int)).max(-1)[drawn]
    fl = d.flash[..., 3] > 0; n = max(fl.sum(), 1)
    # ghost: flash pixels with the same colour as the gun under them (gun mislabelled as flash)
    ghost = fl & (d.gun[..., 3] > 0) & ~I.differs(F, d.gun, 6)
    # specks: dark gun-coloured flash pixels touching the gun (gun outline mislabelled as flash)
    dark = fl & I.grow(d.gun[..., 3] > 0, 1) & gun_colours[S.colour_key(F[..., :3])] & (I.lightness(F[..., :3]) < .3) \
        if d.kind == 'baked' else np.zeros_like(fl)
    redrawn = float(d.labels['redrawn'].sum() / max(drawn.sum(), 1)) if d.kind == 'baked' else 0.0
    return dict(kind=d.kind, match=round(d.match, 3),
                rebuild_mean=round(float(err.mean()), 2) if err.size else 0, rebuild_max=int(err.max()) if err.size else 0,
                flash_px=int(fl.sum()), light_px=int(d.labels['light'].sum()), halo_px=int(d.labels['halo'].sum()),
                ghost_share=round(float(ghost.sum() / n), 3), dark_share=round(float(dark.sum() / n), 3), redrawn=round(redrawn, 3))


def decompose_gun(name, s=Settings(), limit=None):
    """Every firing frame of one gun: [(fire name, pre name, F, Decomp)], plus the gun colour table."""
    seq = S.frame_sequence(S.actors[name][1]); pairs, normal = S.firing_pairs(seq)
    gc = S.gun_colour_table(normal)
    cands = {m: S.frame(m) for m in normal}
    seen, out = set(), []
    for k, pre in pairs:
        if k in seen: continue
        seen.add(k)
        F = S.frame(k)
        same_set = {m: v for m, v in cands.items() if m[:4] == k[:4]} or cands
        pre = pick_pre(F, same_set, s.align_reach) or pre
        P = cands[pre] if pre in cands else S.frame(pre)
        out.append((k, pre, F, decompose(F, P, gc, s, name in s.halo_guns, not_flash_area(k, F.shape[:2]), LIT_GUN.get(k))))
        if limit and len(out) >= limit: break
    return out, gc
