"""F14 split into DECIDE and APPLY. decide + apply on the same frame == f14.tint exactly (checked by firetint.py --selftest).

DECIDE looks at a whole frame and returns
  per-pixel maps: metal weight m, wood weight wd, light/dark class k
  frame numbers:  tone gain g, accent amount A, brightness correction factor
APPLY turns those decisions into colours using another frame's own pixels (lightness, detail, chroma).
A firing frame uses the decisions of its pre-shot frame, moved through the alignment."""
import numpy as np

def setup(f14_module):
    global f14; f14 = f14_module

MAPS = ('m', 'wd', 'k')

def _mmean(L, metal, r):
    mu = np.nanmean(f14.nb(np.where(metal, L, np.nan), r), 0); return np.where(np.isnan(mu), L, mu)

def decide(a, mat):
    """None when F14 would leave the frame untouched."""
    if mat in (None, 'Iron', 'Steel'): return None
    M = f14.analyse(a); al, L, m, mstat = M['al'], M['L'], M['m'], M['mstat']
    metal = m > .5
    if mstat.sum() < 8: return None
    Lm = L[mstat]; g = np.clip(.70 / np.percentile(Lm, 90), .85, 1.25)
    D = float(np.mean(Lm < .25)); A = f14.ss(.52, .60, D)
    t = np.clip(_mmean(L, metal, 1) * g, 0, 1); tm = t[mstat]
    tb, eta = f14.otsu_eta(tm); tb = np.clip(tb, np.percentile(tm, 40), np.percentile(tm, 75)); tu = np.percentile(tm, 85)
    tau = tu + (tb - tu) * f14.ss(.45, .70, eta) * (1 - A)
    k = np.where(al, np.nan_to_num(np.nanmedian(f14.nb(np.where(al, f14.ss(tau - f14.KW, tau + f14.KW, t), np.nan), 1), 0)), 0)
    assert not f14.GLOSSY
    if f14.SMOOTHK: k = f14.smooth_class(L, k, metal)
    dec = dict(m=m, wd=M['wd'], k=k, g=g, A=A, factor=1.0)
    # F11 brightness correction: computed on this frame, kept as a number
    Lmat = _lmat(a, mat, dec, L, M['lab'])
    if mat == 'Daedric': Lmat = Lmat * (1 - f14.DK * f14.ss(.22, .50, np.clip(_mmean(L, metal, 1) * g, 0, 1)) * (1.0 if f14.MONO else k))
    mo = float(L[metal].mean()); mt_ = float(np.clip(Lmat, 0, 1)[metal].mean()); ex = mt_ - mo - f14.BC
    if ex > 0: dec['factor'] = (mt_ - f14.BK * ex) / mt_
    return dec

def _lmat(a, mat, dec, L, lab):
    Lmin, Lmax, gam, h0, h1, h2, Cpk, tp, f, ew, hc, Cc, hpat = f14.MT[mat]
    metal = dec['m'] > .5; g, A, k = dec['g'], dec['A'], dec['k']
    base = _mmean(L, metal, 1); detail = L - base; t = np.clip(base * g, 0, 1)
    c = np.clip((L - _mmean(L, metal, 2)) / .08, -1, 1); edge = f14.ss(.3, 1, c); cav = f14.ss(.3, 1, -c) * f14.ss(.25, .5, t) * (1 - A)
    Lmat = Lmin + (Lmax - Lmin) * t ** gam + detail + .06 * edge * k - .04 * cav
    kk = 1.0 if f14.MONO else k
    return Lmat - A * kk * .5 * np.maximum(Lmat - .50, 0)

def apply(a, mat, dec):
    """RGBA uint8 -> tinted RGBA uint8, using decisions dec (from this frame or moved from another)."""
    if dec is None: return a.copy()
    Lmin, Lmax, gam, h0, h1, h2, Cpk, tp, f, ew, hc, Cc, hpat = f14.MT[mat]
    al = a[..., 3] > 0; lab = f14.lin2lab(f14.s2l(a[..., :3].astype(float))); L = lab[..., 0]
    m, wd, k, g, A = dec['m'], dec['wd'], dec['k'], dec['g'], dec['A']; metal = m > .5
    base = _mmean(L, metal, 1); t = np.clip(base * g, 0, 1)
    c = np.clip((L - _mmean(L, metal, 2)) / .08, -1, 1); edge = f14.ss(.3, 1, c); cav = f14.ss(.3, 1, -c) * f14.ss(.25, .5, t) * (1 - A)
    Lmat = _lmat(a, mat, dec, L, lab); kk = 1.0 if f14.MONO else k
    if mat == 'Daedric':
        Lmat = Lmat * (1 - f14.DK * f14.ss(.22, .50, t) * kk)
        Ls = np.nanmean(f14.nb(np.where(metal, Lmat, np.nan), 1), 0); Ls = np.where(np.isnan(Ls), Lmat, Ls)
        up = np.maximum(f14.ss(f14.DL0, f14.DL1, Ls), f14.ss(f14.DL0, f14.DL1, Lmat)); Cd = np.minimum(f14.DC, f14.DR * Ls) * (1 - up) + f14.DS * up
        sig = f14.ab(Cd, f14.DH0 + (f14.DH1 - f14.DH0) * up); comp = sig
    else:
        hump = np.where(t < tp, .3 + .7 * f14.ss(0, tp, t), 1 + (f - 1) * f14.ss(tp, 1, t) * (1 - A))
        hs = np.where(t < tp, h0 + f14.arc(h1 - h0) * np.clip(t / tp, 0, 1), h0 + f14.arc(h1 - h0) + f14.arc(h2 - h1) * np.clip((t - tp) / (1 - tp), 0, 1))
        sig = f14.ab(Cpk * hump * (1 + ew * edge), hs); comp = f14.ab(np.full_like(t, Cc), np.full_like(t, hc))
    pat = f14.ab(np.full_like(t, .04), np.full_like(t, hpat))
    AB = comp * (1 - k[..., None]) + sig * k[..., None]; AB = AB + (pat - AB) * (.3 * cav)[..., None]; AB = AB + .5 * lab[..., 1:]
    Lmat = Lmat * dec['factor']
    S = (1 - .8 * A) + .8 * A * k; w = (m * S)[..., None]
    o = lab * (1 - w) + np.concatenate([np.clip(Lmat, 0, 1)[..., None], AB], -1) * w
    wh, wc, wl = f14.WD[mat]; Lo = o[..., 0]; Co = np.hypot(o[..., 1], o[..., 2]); ho = np.degrees(np.arctan2(o[..., 2], o[..., 1]))
    wood = np.concatenate([(Lo * wl)[..., None], f14.ab(Co * wc, ho + .8 * f14.arc(wh - ho))], -1); o = o + (wood - o) * (.7 * wd)[..., None]
    assert not f14.LIGHT
    b = a.copy(); b[al, :3] = np.floor(f14.l2s(np.clip(f14.gamut(o[al]), 0, 1)) + .5).astype(np.uint8)
    return b
