"""Speed layer for review renders (harness only; the F14 reference file is unchanged).
- f14.analyse and f14.surfaces are cached by input bytes: they do not depend on the material, so the 8 materials share them.
- f14.smooth_class is vectorised with bincount (same result as the per-surface loop).
import fast  (after method) to switch it on."""
import hashlib, numpy as np
import method
f14 = method.f14
_orig_analyse, _orig_surfaces = f14.analyse, f14.surfaces
_A, _S = {}, {}
def _key(*arrs): h = hashlib.blake2b(digest_size=16); [h.update(np.ascontiguousarray(a).tobytes()) for a in arrs]; return h.digest()

def analyse(a):
    k = _key(a)
    if k not in _A:
        if len(_A) > 64: _A.clear()
        _A[k] = _orig_analyse(a)
    return {n: (v.copy() if isinstance(v, np.ndarray) else v) for n, v in _A[k].items()}

def surfaces(L, metal):
    k = _key(L, metal)
    if k not in _S:
        if len(_S) > 64: _S.clear()
        _S[k] = _orig_surfaces(L, metal)
    return _S[k]

def smooth_class(L, k, metal, info=None):
    lab = surfaces(L, metal); k = k.copy(); sel = lab >= 0
    if not sel.any(): return k
    u, inv = np.unique(lab[sel], return_inverse=True)
    n = np.bincount(inv); hi = np.bincount(inv, (k[sel] > .5).astype(float)) / n; km = np.bincount(inv, k[sel]) / n
    hit = (n >= f14.SMIN) & (np.minimum(hi, 1 - hi) >= f14.SMIX)
    ks = k[sel]; ks = np.where(hit[inv], km[inv], ks); k[sel] = ks
    if info is not None: info['surfaces'] = [(int(a), round(float(b), 2)) for a, b in zip(n[hit], hi[hit])]
    return k

f14.analyse, f14.surfaces, f14.smooth_class = analyse, surfaces, smooth_class

# alignment and pixel classes depend on the frames only, not the material
_orig_align, _orig_classify = method.align_pre_frame, method.classify_pixels
_AL, _CL = {}, {}
def align_pre_frame(F, P, gun_colours=None):
    k = _key(F, P) + bytes([method.ALIGN_ON_GUN_COLOURS, gun_colours is None]) + str(id(gun_colours)).encode()
    if k not in _AL:
        if len(_AL) > 64: _AL.clear()
        _AL[k] = _orig_align(F, P, gun_colours)
    dy, dx = _AL[k]; return dy.copy(), dx.copy()
def classify_pixels(F, Pa, gun_colours):
    k = _key(F, Pa) + bytes([method.FLAME_ON_GUN]) + str(id(gun_colours)).encode()
    if k not in _CL:
        if len(_CL) > 64: _CL.clear()
        _CL[k] = _orig_classify(F, Pa, gun_colours)
    return {n: (v.copy() if isinstance(v, np.ndarray) else v) for n, v in _CL[k].items()}
method.align_pre_frame, method.classify_pixels = align_pre_frame, classify_pixels

# crop: every frame of one gun goes onto the same smaller window of the canvas (margin covers the +-40 px alignment
# search; the window starts and ends on the 12 px alignment block grid, so blocks are the same blocks)
MARGIN, GRID = 48, 12
def crop_box(canvases):
    m = np.zeros(canvases[0].shape[:2], bool)
    for c in canvases: m |= c[..., 3] > 0
    ys, xs = np.nonzero(m); H, W = m.shape
    y0 = max(0, (ys.min() - MARGIN) // GRID * GRID); x0 = max(0, (xs.min() - MARGIN) // GRID * GRID)
    y1 = min(H, -(-(ys.max() + 1 + MARGIN) // GRID) * GRID); x1 = min(W, -(-(xs.max() + 1 + MARGIN) // GRID) * GRID)
    return slice(y0, y1), slice(x0, x1)
