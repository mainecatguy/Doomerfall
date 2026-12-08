"""Tinting a DRLA firing frame. Big-picture steps, one function each:

  1. align_pre_frame   where each part of the pre-shot frame is in the firing frame (recoil moves the gun)
  2. classify_pixels   which firing-frame pixels are gun and which are flame
  3. move_decisions    F14's decisions (metal, wood, light/dark class) made on the pre-shot frame, moved onto the firing frame
  4. tint_gun          F14 applied to the firing frame's own gun pixels with those decisions
  5. finish            highlights and white wash, both judged against the pre-shot brightness; flame pixels stay original

Normal (non-firing) frames just use tint_normal: F14 plus its highlight rule.
"""
import importlib.util, os
import numpy as np
from PIL import Image
import drla, f14split

TOOLS = os.path.dirname(os.path.abspath(__file__))   # the F14 file beside this one (identical to the earlier worktree copy)
spec = importlib.util.spec_from_file_location('f14', os.path.join(TOOLS, 'material_tint_F14.py'))
f14 = importlib.util.module_from_spec(spec); spec.loader.exec_module(f14)
f14.LIGHT.clear()                                    # owner: no recolouring of lights
f14split.setup(f14)

# settings that change behaviour (the defaults reproduce v5)
EDGE_FILL = True         # alignment blocks with too little gun take neighbouring blocks' shifts
GUN_GROW = 2             # firing pixels this far outside the aligned gun can still be gun (if their colour is a gun colour)
DECISION_SPREAD = 3      # moved decisions are spread this far past the aligned gun's outline
FLAME_ON_GUN = True      # saturated colours the gun never has, on top of the gun, count as flame
HIGHLIGHT_TARGET = None   # None: highlights fade back to the original pixel. Else f(rgb8) -> linear RGB they fade to instead (plan B looks)
ALIGN_ON_GUN_COLOURS = True   # blocks are matched only on firing pixels whose colour the gun has (not on flame)

# ------------------------------------------------------------------ small helpers
def to_linear(rgb8): return f14.s2l(rgb8.astype(float))
def to_srgb8(lin):   return np.floor(f14.l2s(lin) + .5).astype(np.uint8)
def lightness(rgb8): return f14.lin2lab(to_linear(rgb8))[..., 0]
def ramp(a, b, x):   return f14.ss(a, b, x)
def saturation(rgb8):
    rgb = rgb8.astype(float); mx, mn = rgb.max(-1), rgb.min(-1); return np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
LUMA = np.array([.2126, .7152, .0722])
def shift(a, dy, dx): return np.roll(np.roll(a, dy, 0), dx, 1)
def grow(m, n):
    for _ in range(n): p = np.pad(m, 1); m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m
def box_sum(x, r):
    c = np.pad(x, ((r + 1, r), (r + 1, r))).cumsum(0).cumsum(1); k = 2 * r + 1
    return c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
def box_mean(v, known, r):
    """Mean of v over `known` pixels in a (2r+1)^2 box (0 where none)."""
    den = box_sum(known.astype(float), r); return np.where(den > 0, box_sum(np.where(known, v, 0), r) / np.maximum(den, 1e-9), 0)
def spread_out(v, known, n):
    """Pixels outside `known` take the mean of known 4-neighbours, repeated n times outward."""
    v = np.where(known, v, 0.0); known = known.copy()
    for _ in range(n):
        p = np.pad(v, 1); q = np.pad(known, 1).astype(float)
        s = p[:-2, 1:-1] * q[:-2, 1:-1] + p[2:, 1:-1] * q[2:, 1:-1] + p[1:-1, :-2] * q[1:-1, :-2] + p[1:-1, 2:] * q[1:-1, 2:]
        c = q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]
        new = ~known & (c > 0); v[new] = s[new] / c[new]; known |= new
    return v
def detail(L, m):
    """Lightness minus its 5x5 mean over mask m: the drawn detail, mostly unaffected by smooth lighting."""
    mu = np.nanmean(f14.nb(np.where(m, L, np.nan), 2), 0); return np.nan_to_num(L - mu) * m

# ------------------------------------------------------------------ normal frames
SPECK_KEEP = False       # small isolated white patches do not keep their white: they are tinted with the metal around them
SPECK_SMALL, SPECK_BIG = 8, 30   # patch size (px): at most SMALL -> fully tinted, at least BIG -> kept white as now
TINTED_GLINTS = False    # kept highlights take the material's hue (original lightness, tinted chroma); pure white stays white
def speck_factor(L, al):
    """Per pixel 0..1: how much of the white keep survives, from the size of the white patch it belongs to."""
    lbl, n = f14.label(al & (L > .91))
    if not n: return np.ones(L.shape)
    size = np.bincount(lbl.ravel()); size[0] = 10 ** 6
    return ramp(SPECK_SMALL, SPECK_BIG, size[lbl].astype(float))
GLINT_C = .07            # chroma of a tinted glint (F14's own light metal is nearly grey, so its chroma is not used)
GLINT_DIM = .06          # glints come down this much in OKLab L so they can hold colour (sRGB has almost no chroma near white); pure white stays
def glint_lin(orig_lin, tint_lin, al):
    """Highlight colour, linear: lightness of the original pixel, chroma GLINT_C, hue = the gun's median tinted-metal hue
    (one hue per gun, so neighbouring glints match). Fitted into sRGB, so near-pure white stays white."""
    lo = f14.lin2lab(np.clip(orig_lin, 0, 1)); lt = f14.lin2lab(np.clip(tint_lin, 0, 1))
    C = np.hypot(lt[..., 1], lt[..., 2]); sel = al & (C > .02)
    if not sel.any(): return orig_lin
    h = np.arctan2(np.median(lt[..., 2][sel]), np.median(lt[..., 1][sel]))
    Lg = lo[..., 0] - GLINT_DIM * (1 - ramp(.985, 1.0, lo[..., 0]))
    lab = np.stack([Lg, np.full(lo.shape[:-1], GLINT_C * np.cos(h)), np.full(lo.shape[:-1], GLINT_C * np.sin(h))], -1)
    sh = lab.shape; return np.clip(f14.gamut(lab.reshape(-1, 3)), 0, 1).reshape(sh)

def keep_rule(k, L_size, al, orig_lin, tint_lin):
    """Highlight keep shared by firing frames: speck patches are judged on L_size (the pre-shot gun, so the same every
    shot). Returns (k[..., None], colour the highlight fades to, linear)."""
    if SPECK_KEEP: k = k * speck_factor(L_size, al)
    keep = orig_lin
    if TINTED_GLINTS: keep = glint_lin(orig_lin, tint_lin, al)
    return k[..., None], keep

def tint_normal(a, mat):
    """F14, then its highlight rule: pixels with OKLab L .85-.97 fade back to their own colour."""
    t = f14split.apply(a, mat, f14split.decide(a, mat))      # == f14.tint (checked), and follows plan B overrides
    L = lightness(a[..., :3]); k = ramp(.85, .97, L)
    if SPECK_KEEP: k = k * speck_factor(L, a[..., 3] > 0)
    k = k[..., None]
    keep = a[..., :3].astype(float) if HIGHLIGHT_TARGET is None else f14.l2s(HIGHLIGHT_TARGET(a[..., :3]))
    if TINTED_GLINTS and mat not in (None, 'Iron', 'Steel'): keep = f14.l2s(glint_lin(to_linear(a[..., :3]), to_linear(t[..., :3]), a[..., 3] > 0))
    t[..., :3] = np.floor(t[..., :3] * (1 - k) + keep * k + .5).astype(np.uint8); return t

# ------------------------------------------------------------------ 1. align
def align_pre_frame(F, P, gun_colours=None):
    """Returns (dy, dx) per pixel: P[y - dy, x - dx] is the same part of the gun as F[y, x].
    a) one whole-frame shift, by matching drawn detail (outlines are clipped by the screen edge, so not those)
    b) each 12x12 block refines it within +-10 px; median-smoothed, interpolated to pixels.
       Blocks are judged only on firing pixels with gun colours, so a block that is mostly flame is not matched to the flame."""
    of, op = F[..., 3] > 0, P[..., 3] > 0
    ofb = of & gun_colours[drla.colour_key(F[..., :3])] if (ALIGN_ON_GUN_COLOURS and gun_colours is not None) else of
    df, dp = detail(lightness(F[..., :3]), of), detail(lightness(P[..., :3]), op)
    ys, xs = np.nonzero(of | op)
    y0, y1, x0, x1 = max(ys.min() - 32, 0), ys.max() + 33, max(xs.min() - 32, 0), xs.max() + 33
    fc, pc, dfc, dpc = of[y0:y1, x0:x1], op[y0:y1, x0:x1], df[y0:y1, x0:x1], dp[y0:y1, x0:x1]
    best = (1e9, 0, 0)
    for sy in range(-30, 31):
        for sx in range(-30, 31):
            m = fc & shift(pc, sy, sx)
            if m.sum() < .3 * pc.sum(): continue
            e = np.median(np.abs(dfc[m] - shift(dpc, sy, sx)[m]))
            if e < best[0]: best = (e, sy, sx)
    _, Ry, Rx = best
    B, R = 12, 10; H, W = of.shape; by, bx = np.arange(0, H, B), np.arange(0, W, B)
    fy = np.full((len(by), len(bx)), float(Ry)); fx = np.full_like(fy, float(Rx)); searched = np.zeros(fy.shape, bool)
    cands = [(Ry + a, Rx + b) for a in range(-R, R + 1) for b in range(-R, R + 1)]
    moved = {c: (shift(dp, *c), shift(op, *c)) for c in cands}
    for i, y in enumerate(by):
        for j, x in enumerate(bx):
            fo = ofb[y:y + B, x:x + B]
            if fo.sum() < 20: continue
            dfb = df[y:y + B, x:x + B]; be = 1e9
            for c in cands:
                d, o = moved[c]; m = fo & o[y:y + B, x:x + B]
                if m.sum() < .6 * fo.sum(): continue
                e = np.abs(dfb[m] - d[y:y + B, x:x + B][m]).mean() + .002 * (abs(c[0] - Ry) + abs(c[1] - Rx))
                if e < be: be, (fy[i, j], fx[i, j]) = e, c
            searched[i, j] = be < 1e9
    if EDGE_FILL and searched.any():
        while not searched.all():
            sp = np.pad(searched, 1).astype(float); yp = np.pad(np.where(searched, fy, 0), 1); xp = np.pad(np.where(searched, fx, 0), 1)
            win = lambda q: sum(q[a:a + fy.shape[0], b:b + fy.shape[1]] for a in range(3) for b in range(3))
            n = win(sp); new = ~searched & (n > 0)
            if not new.any(): break
            fy[new] = win(yp)[new] / n[new]; fx[new] = win(xp)[new] / n[new]; searched |= new
    def median3(f): p = np.pad(f, 1, mode='edge'); return np.median([p[a:a + f.shape[0], b:b + f.shape[1]] for a in range(3) for b in range(3)], 0)
    def to_pixels(f):
        iy = np.clip((np.arange(H) - B / 2) / B, 0, f.shape[0] - 1); ix = np.clip((np.arange(W) - B / 2) / B, 0, f.shape[1] - 1)
        y0, x0 = np.floor(iy).astype(int), np.floor(ix).astype(int)
        y1, x1 = np.minimum(y0 + 1, f.shape[0] - 1), np.minimum(x0 + 1, f.shape[1] - 1); wy, wx = (iy - y0)[:, None], (ix - x0)[None]
        return np.rint(f[y0][:, x0] * (1 - wy) * (1 - wx) + f[y0][:, x1] * (1 - wy) * wx + f[y1][:, x0] * wy * (1 - wx) + f[y1][:, x1] * wy * wx).astype(int)
    return to_pixels(median3(fy)), to_pixels(median3(fx))

def move(img, dy, dx):
    """img moved by the per-pixel shift; empty where nothing lands."""
    H, W = dy.shape; yy, xx = np.mgrid[0:H, 0:W]; sy, sx = yy - dy, xx - dx
    ok = (sy >= 0) & (sy < H) & (sx >= 0) & (sx < W); out = np.zeros_like(img); out[ok] = img[sy[ok], sx[ok]]; return out

# ------------------------------------------------------------------ 2. classify
def classify_pixels(F, Pa, gun_colours):
    """Returns masks over the firing frame: gun (tinted), flame (kept), flame_on_gun (kept, inside the aligned gun)."""
    of, pa = F[..., 3] > 0, Pa[..., 3] > 0
    known = gun_colours[drla.colour_key(F[..., :3])]
    gun = of & grow(pa, GUN_GROW) & (pa | known)
    flame_on_gun = gun & ~known & (saturation(F[..., :3]) > .5) if FLAME_ON_GUN else np.zeros_like(gun)
    gun &= ~flame_on_gun
    return dict(gun=gun, flame=of & ~gun & ~flame_on_gun, flame_on_gun=flame_on_gun, pre_outline=pa)

# ------------------------------------------------------------------ 3. move decisions
def move_decisions(P, dy, dx, pa, mat):
    dec = f14split.decide(P, mat)
    if dec is None: return None
    moved = dict(dec)
    for key in f14split.MAPS: moved[key] = spread_out(move(dec[key], dy, dx), pa, DECISION_SPREAD)
    return moved

# ------------------------------------------------------------------ 4. tint
def tint_gun(F, gun, decisions, mat):
    G = F.copy(); G[..., 3] = np.where(gun, F[..., 3], 0)
    return f14split.apply(G, mat, decisions)

# ------------------------------------------------------------------ 5. finish
def finish(F, T, Pa, gun):
    pa = Pa[..., 3] > 0
    f, t = to_linear(F[..., :3]), to_linear(T[..., :3])
    Lpre = spread_out(np.where(pa, lightness(Pa[..., :3]), 0), pa, DECISION_SPREAD)
    k = ramp(.85, .97, np.minimum(Lpre, lightness(F[..., :3])))                     # highlight: the gun's own, before the shot
    k, keep = keep_rule(k, Lpre, pa, f if HIGHLIGHT_TARGET is None else HIGHLIGHT_TARGET(F[..., :3]), t)
    out = t * (1 - k) + keep * k
    Yf = f @ LUMA; Yp = spread_out(np.where(pa, to_linear(Pa[..., :3]) @ LUMA, 0), pa, DECISION_SPREAD)
    wash = np.clip((Yf - Yp) / np.maximum(1 - Yp, 1e-3), 0, 1) ** 2                  # how far the flash pushed it toward white
    wash = box_mean(wash, gun, 1)[..., None]
    out = out * (1 - wash) + f * wash
    R = F.copy(); R[gun, :3] = to_srgb8(out[gun]); return R

# ------------------------------------------------------------------ the whole firing frame
def tint_firing(F, P, mat, gun_colours, debug=None):
    dy, dx = align_pre_frame(F, P, gun_colours); Pa = move(P, dy, dx)
    masks = classify_pixels(F, Pa, gun_colours)
    if debug is not None: debug.update(masks)
    dec = move_decisions(P, dy, dx, masks['pre_outline'], mat)
    if dec is None: return F.copy()
    T = tint_gun(F, masks['gun'], dec, mat)
    return finish(F, T, Pa, masks['gun'])

def mask_view(F, masks):
    """Debug picture: gun green, flame red, flame on gun magenta, split lasso yellow, firing pixels dimmed underneath;
    the aligned pre-shot outline drawn in white."""
    v = F.copy(); v[..., :3] = (v[..., :3] * .35).astype(np.uint8)
    for name, col in (('gun', (40, 200, 60)), ('flame', (230, 50, 40)), ('flame_on_gun', (230, 60, 230)), ('lasso', (240, 210, 0))):
        if name not in masks: continue
        m = masks[name]; v[m, :3] = (v[m, :3] * .4 + np.array(col) * .6).astype(np.uint8)
    pa = masks['pre_outline']; edge = grow(pa, 1) & ~pa; v[edge] = (255, 255, 255, 255)
    return v

# ------------------------------------------------------------------ glow-map variant (owner idea, 2026-12-07)
# The flash's light = firing frame minus the aligned pre-shot frame. Measured per pixel it is noisy (pixellated),
# so: lasso the whole glowing area, average the glow inside it, and use that smooth map as the light.
GLOW_MIN = .03           # linear, brightest channel: less added light than this is not glow
GLOW_CLOSE = 4           # lasso: grow then shrink this many px, so gaps between lit pixels join one area
GLOW_SMOOTH = 3          # averaging radius inside the lasso
GLOW_TOUCH_FLAME = 3     # keep only lit areas within this many px of the flame (misalignment specks are not glow)
GLOW_DENOISE = 0         # >0: a lit pixel needs this many lit 8-neighbours, and lit specks under 12 px go;
                         # the dropped pixels are rebuilt from the aligned pre-shot frame (no glow, just the metal)
GLOW_FOLLOW_SURFACE = False   # spread the smooth glow by the pre-shot metal's brightness (bright parts catch more light)
def shrink(m, n): return ~grow(~m, n)

def glow_map(F, Pa, flame=None):
    """Returns (raw glow, lasso, smooth glow), all over the firing frame, linear RGB."""
    of, pa = F[..., 3] > 0, Pa[..., 3] > 0; both = of & pa
    raw = np.where(both[..., None], np.clip(to_linear(F[..., :3]) - to_linear(Pa[..., :3]), 0, None), 0)
    lit = both & (raw.max(-1) > GLOW_MIN)
    dropped = np.zeros_like(lit)
    if GLOW_DENOISE:
        q = np.pad(lit, 1).astype(int); H, W = lit.shape
        n8 = sum(q[a:a + H, b:b + W] for a in range(3) for b in range(3)) - lit
        clean = lit & (n8 >= GLOW_DENOISE); lbl, n = f14.label(clean)
        for i in range(1, n + 1):
            r = lbl == i
            if r.sum() < 12: clean &= ~r
        dropped = lit & ~clean; lit = clean
        raw = np.where(dropped[..., None], 0, raw)
    lasso = shrink(grow(lit, GLOW_CLOSE), GLOW_CLOSE) & of
    if flame is not None and GLOW_TOUCH_FLAME:
        near = grow(flame, GLOW_TOUCH_FLAME); lbl, n = f14.label(lasso); keep = np.zeros_like(lasso)
        for i in range(1, n + 1):
            r = lbl == i
            if (r & near).any(): keep |= r
        lasso = keep
    smooth = np.stack([box_mean(raw[..., c], lasso & both, GLOW_SMOOTH) for c in range(3)], -1)
    smooth *= box_mean(lasso.astype(float), np.ones_like(lasso), 2)[..., None]       # soft lasso edge
    if GLOW_FOLLOW_SURFACE:   # same total light per neighbourhood, shared out by how bright the original metal is
        Yp = to_linear(Pa[..., :3]) @ LUMA; Yf = to_linear(F[..., :3]) @ LUMA
        Ys = np.where(both, Yp, Yf) + .01
        w = np.clip(Ys / np.maximum(box_mean(Ys, lasso | both, GLOW_SMOOTH), 1e-3), 0, 3)
        smooth = smooth * w[..., None]
    return raw, lasso, smooth, dropped

def tint_firing_glow(F, P, mat, gun_colours, debug=None):
    """1 align  2 classify (no flame-on-gun guess)  3 glow map  4 tint the firing frame's metal with the glow taken off
    5 add the glow back; pixels the smooth glow can't explain (blown to white) fade to the original."""
    dy, dx = align_pre_frame(F, P, gun_colours); Pa = move(P, dy, dx)
    global FLAME_ON_GUN; keep, FLAME_ON_GUN = FLAME_ON_GUN, False
    try: masks = classify_pixels(F, Pa, gun_colours)
    finally: FLAME_ON_GUN = keep
    raw, lasso, glow, dropped = glow_map(F, Pa, masks['flame'])
    glow = np.where(dropped[..., None], 0, glow)
    if debug is not None: debug.update(masks, raw=raw, lasso=lasso, glow=glow, dropped=dropped)
    dec = move_decisions(P, dy, dx, masks['pre_outline'], mat)
    if dec is None: return F.copy()
    gun = masks['gun']; f = to_linear(F[..., :3])
    U = F.copy(); U[..., :3] = to_srgb8(np.clip(f - glow, 0, 1))                       # the metal without the flash
    U[dropped, :3] = Pa[dropped, :3]                                                   # dropped specks: the pre-shot metal
    f = np.where(dropped[..., None], to_linear(Pa[..., :3]), f)
    T = tint_gun(U, gun, dec, mat)
    k = ramp(.85, .97, lightness(U[..., :3]))                                          # F14 highlight rule, on the unlit metal
    k, keep = keep_rule(k, lightness(Pa[..., :3]), Pa[..., 3] > 0, to_linear(U[..., :3]), to_linear(T[..., :3]))
    t = to_linear(T[..., :3]) * (1 - k) + keep * k
    out = np.clip(t + glow, 0, 1)
    unexplained = np.clip((f - np.clip(to_linear(U[..., :3]) + glow, 0, 1)).max(-1) / .25, 0, 1)   # sharper/brighter than the smooth glow
    white = ramp(.80, .98, f.max(-1)) * unexplained                                    # only blown-out pixels keep the original
    out = out * (1 - white[..., None]) + f * white[..., None]
    R = F.copy(); R[gun, :3] = to_srgb8(out[gun]); return R

# ------------------------------------------------------------------ per-gun choice (owner, 2026-12-07)
GLINT_GUNS = {'RLHighPowerBFG9000', 'RLBFG9000', 'RLHighPowerTristarBlaster', 'RLZeusCannon', 'RLTriadCannon',  # owner 2026-12-07:
              'RLTristarBlaster', 'RLCombatTranslocator', 'RLHeavyPlasmaShotgun', 'RLEnergysaw', 'RLLightweaver',    # white sheen all
              'RLMIRVLauncher', 'RLNanoManufactureAmmoTristarBlaster',    # over -> SPECK_KEEP + TINTED_GLINTS (a nano gun here: tint, then teal swap)
              'RLNanoShrapnelPlasmaShotgun'}    # owner 2026-12-07: a regular gun here (run.NOT_NANO): full tint + speck fix + glints, no teal swap
GLOW_MAP_GUNS = {'RLTristarBlaster'}    # firing frames use the cleaned glow map (denoise 4, follows surface)

# ------------------------------------------------------------------ split method (option 1)
SPLIT_HUE = 35        # degrees: lasso pixels must be within this of the flash hue
SPLIT_MIN_C = .03     # and at least this colourful
SPLIT_GLOW_MATERIAL = 0.0   # 0: flash added back as measured. 1: flash x (tinted metal / grey metal) per channel,
                            # i.e. the new metal reflects the flash in its own colour (physically right). In between: blend
HUE_PUSH = .7         # option 3: share of the way to the material hue

def lab_of(rgb8): return f14.lin2lab(to_linear(rgb8))
def hue(lab): return np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360

def flash_colour(F, flame):
    """Linear RGB direction of the flash (max channel 1), or None if the flash is not coloured."""
    lab = lab_of(F[..., :3]); C = np.hypot(lab[..., 1], lab[..., 2]); sel = flame & (C > .08)
    if sel.sum() < 20: return None, None
    c = np.median(to_linear(F[..., :3])[sel], 0); c = c / max(c.max(), 1e-6)
    return c, float(np.degrees(np.arctan2(np.median(lab[..., 2][sel]), np.median(lab[..., 1][sel]))) % 360)

def split(f, c):
    """f = g*(1,1,1) + s*c with g, s >= 0 (least squares). Returns g (grey level), s (flash amount)."""
    A = np.stack([np.ones(3), c], 1); AtA = A.T @ A; inv = np.linalg.inv(AtA)
    gs = (f @ A) @ inv.T; g, s = gs[..., 0], gs[..., 1]
    neg_s = s < 0; g = np.where(neg_s, f.mean(-1), g); s = np.where(neg_s, 0, s)
    neg_g = g < 0; s = np.where(neg_g, (f @ c) / (c @ c), s); g = np.where(neg_g, 0, g)
    return g, s

_REFL = {}
def material_reflectance(P, mat):
    """How the material reflects light, per channel, relative to the stock metal: median of tinted / original over the
    pre-shot frame's lit metal. One colour per gun and material; per-pixel ratios are noisy."""
    key = (P.tobytes().__hash__(), mat, f14.MT[mat] if mat in f14.MT else None)
    if key not in _REFL:
        dec = f14split.decide(P, mat); r = np.ones(3)
        if dec is not None:
            T = f14split.apply(P, mat, dec); p = to_linear(P[..., :3]); grey = p.mean(-1, keepdims=True)
            ok = (dec['m'] > .5) & (grey[..., 0] > .05)
            if ok.sum() >= 8: r = np.median(to_linear(T[..., :3])[ok] / grey[ok], 0)
        _REFL[key] = r
    return _REFL[key]

def tint_firing_split(F, P, mat, gc, debug=None):
    """Main firing-frame method (owner, 2026-12-07): current method, except metal next to the flame that carries the
    flash colour is split into grey metal + flash colour; the metal is tinted and the flash added back."""
    dy, dx = align_pre_frame(F, P, gc); Pa = move(P, dy, dx)
    global FLAME_ON_GUN; keep, FLAME_ON_GUN = FLAME_ON_GUN, False
    try: masks = classify_pixels(F, Pa, gc)
    finally: FLAME_ON_GUN = keep
    gun = masks['gun']; dec = move_decisions(P, dy, dx, masks['pre_outline'], mat)
    if dec is None: return F.copy()
    c, hf = flash_colour(F, masks['flame'])
    lasso = np.zeros_like(gun)
    if c is not None and (c.max() - c.min()) > .3:                 # a coloured flash
        lab = lab_of(F[..., :3]); C = np.hypot(lab[..., 1], lab[..., 2])
        tinted_like = gun & (dec['m'] > .5) & (C > SPLIT_MIN_C) & (np.abs(f14.arc(hue(lab) - hf)) < SPLIT_HUE)   # metal only (not the hand)
        area = shrink(grow(tinted_like, 3), 3) & gun & (dec['m'] > .5); lbl, n = f14.label(area); near = grow(masks['flame'], 3)
        for i in range(1, n + 1):
            r = lbl == i
            if (r & near).any(): lasso |= r
    f = to_linear(F[..., :3]); U = F.copy(); flash = np.zeros_like(f)
    if lasso.any():
        g, s = split(f[lasso], c); U[lasso, :3] = to_srgb8(np.repeat(g[:, None], 3, 1)); flash[lasso] = s[:, None] * c
    if debug is not None: debug.update(masks, lasso=lasso)
    T = tint_gun(U, gun, dec, mat)
    out = finish(F, T, Pa, gun & ~lasso)                    # outside the lasso: exactly the current method
    if SPLIT_GLOW_MATERIAL and lasso.any():                        # the new metal reflects the flash in its own colour
        ratio = material_reflectance(P, mat)                        # one colour per gun and material (same every shot)
        flash = flash * (1 - SPLIT_GLOW_MATERIAL + SPLIT_GLOW_MATERIAL * np.clip(ratio, 0, 3))
    t = np.clip(to_linear(T[..., :3]) + flash, 0, 1)
    white = ramp(.80, .98, f.max(-1))[..., None]                    # blown-out flash core keeps the original
    t = t * (1 - white) + f * white
    out[lasso, :3] = to_srgb8(t[lasso]); return out


def tint_firing_for(name, F, P, mat, gun_colours, debug=None):
    """The main converter's firing-frame step: glow map for the listed guns, otherwise the split method."""
    global GLOW_DENOISE, GLOW_FOLLOW_SURFACE
    if name not in GLOW_MAP_GUNS: return tint_firing_split(F, P, mat, gun_colours, debug)
    saved = GLOW_DENOISE, GLOW_FOLLOW_SURFACE; GLOW_DENOISE, GLOW_FOLLOW_SURFACE = 4, True
    try: return tint_firing_glow(F, P, mat, gun_colours, debug)
    finally: GLOW_DENOISE, GLOW_FOLLOW_SURFACE = saved
