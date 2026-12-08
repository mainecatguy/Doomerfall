"""Doomerfall weapon material tint, rule F11, as one standalone file (numpy + Pillow only).

The rule works from each sprite's own pixels: no new art, no per-gun cases. Iron and Steel are untinted.
F11 = F8 pipeline + Daedric "one red family" + wood shading pixels stay wood + Elven hot pink / Mithril emerald lights
      + Dwarven darker, greyer, near-neutral highlights + guns far brighter than the original are dimmed a little.

Usage:
  python material_tint.py demo  [--drla DIR] [--out DIR]      first-person (and pickup) demo sheets
  python material_tint.py tint  IN.png MATERIAL OUT.png       tint one sprite (offsets in grAb are kept)
  python material_tint.py sheet IN.png [IN2.png ...] --out F  one sprite per row, every material across
"""
import os, re, io, sys, struct, argparse, warnings
import numpy as np
from PIL import Image, ImageDraw, ImageFont
warnings.simplefilter('ignore')

MATERIALS = ['Silver', 'Elven', 'Dwarven', 'Mithril', 'Adamantium', 'Ebony', 'Orcish', 'Daedric']

# ---------------------------------------------------------------- colour space (OKLab) ------------
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])
iM1, iM2 = np.linalg.inv(M1), np.linalg.inv(M2)
def s2l(c): c = c / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055) * 255
def lin2lab(x): return np.cbrt(x @ M1.T) @ M2.T
def lab2lin(x): return ((x @ iM2.T) ** 3) @ iM1.T
def gamut(lab):
    """Keep L and hue, scale chroma down until the colour fits sRGB."""
    rgb = lab2lin(lab); bad = ((rgb < -1e-6) | (rgb > 1 + 1e-6)).any(-1)
    if not bad.any(): return rgb
    B = lab[bad]; lo = np.zeros(len(B)); hi = np.ones(len(B))
    for _ in range(30):
        k = (lo + hi) / 2; t = B.copy(); t[:, 1:] *= k[:, None]; r = lab2lin(t)
        ok = ((r >= -1e-6) & (r <= 1 + 1e-6)).all(-1); lo = np.where(ok, k, lo); hi = np.where(ok, hi, k)
    t = B.copy(); t[:, 1:] *= lo[:, None]; rgb[bad] = lab2lin(t)
    return rgb

# ---------------------------------------------------------------- small helpers -------------------
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def nb(X, r):
    H, W = X.shape; P = np.pad(X, r, constant_values=np.nan)
    return np.stack([P[y:y + H, x:x + W] for y in range(2 * r + 1) for x in range(2 * r + 1)])
def arc(d): return ((d + 180) % 360) - 180
def ab(C, h): return np.stack([C * np.cos(np.radians(h)), C * np.sin(np.radians(h))], -1)
def otsu_eta(x, bins=256):
    h, e = np.histogram(x, bins, (0, 1)); c = (e[:-1] + e[1:]) / 2; w = np.cumsum(h); mu = np.cumsum(h * c); W = w[-1]
    w0 = w[:-1]; w1 = W - w0; ok = (w0 > 0) & (w1 > 0); m0 = mu[:-1] / np.maximum(w0, 1); m1 = (mu[-1] - mu[:-1]) / np.maximum(w1, 1)
    v = np.where(ok, w0 * w1 * (m0 - m1) ** 2 / W ** 2, -1); i = np.argmax(v); tot = np.var(x)
    return e[1:][i], (v[i] / tot if tot > 0 else 0.)
def label(mask):
    """8-connected flood-fill labelling."""
    H, W = mask.shape; lbl = np.zeros((H, W), int); n = 0
    for y in range(H):
        for x in range(W):
            if mask[y, x] and not lbl[y, x]:
                n += 1; st = [(y, x)]; lbl[y, x] = n
                while st:
                    cy, cx = st.pop()
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            yy, xx = cy + dy, cx + dx
                            if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lbl[yy, xx]: lbl[yy, xx] = n; st.append((yy, xx))
    return lbl, n

# ---------------------------------------------------------------- tables --------------------------
#            Lmin Lmax  gam   h0  h1  h2  Cpk   tp   f    ew   hc   Cc   hpat
MT = {'Silver':    (.10, 1.00, 0.85, 80, 80, 80, .012, .45, .25, -.5, 255, .012, 255),
      'Elven':     (.08, .97, 0.90, 150, 125, 105, .050, .45, .25, -.5, 195, .030, 195),
      'Dwarven':   (.06, .85, 1.15, 45, 60, 62, .068, .45, .08, -.5, 50, .020, 165),
      'Mithril':   (.08, .98, 0.95, 270, 250, 220, .055, .45, .25, -.5, 265, .030, 265),
      'Adamantium':(.06, .80, 1.40, 240, 215, 195, .040, .45, .25, -.5, 250, .015, 250),
      'Ebony':     (.09, .79, 2.02, 305, 292, 275, .038, .30, .50, -.5, 298, .015, 295),  # a bit lighter, more purple (owner 2026-12-07)
      'Orcish':    (.06, .72, 1.15, 150, 130, 112, .065, .45, .25, -.5, 55, .035, 50),
      'Daedric':   (.08, .69, 1.50, 20, 20, 60, .100, .22, 1.0, -.5, 20, .075, 15)}  # toward crimson: a bit lighter range (owner 2026-12-07)
WD = {'Silver': (75, .45, 1.05), 'Elven': (95, .70, 1.15), 'Dwarven': (35, 1.10, .80), 'Mithril': (80, .25, 1.20),  # wood: hue, chroma x, L x
      'Adamantium': (55, .60, .65), 'Ebony': (300, .25, .40), 'Orcish': (85, .80, .75), 'Daedric': (20, 1.00, .45)}
LIGHT = {'Silver': 200, 'Elven': 354, 'Dwarven': 250, 'Mithril': 155, 'Adamantium': 75, 'Ebony': 235, 'Daedric': 305}  # Orcish: lights untouched
WF1, WF2 = .6, .25                         # wood feather weights 1 and 2 px out
DK = .25                                   # Daedric: darkening of the light metal
WSL = .30                                  # wood shadows: darkness limit
DC, DS, DR, DL0, DL1, DH0, DH1 = .100, .022, .45, .20, .42, 16, 28   # Daedric red family
BC, BK = .10, .5                           # brightness: allowed rise, share of the excess removed
KW = .03                                   # F12: half-width of the soft light/dark class step
MONO = False                               # F12: darkening follows brightness, not the class, so lighting never inverts

# ---------------------------------------------------------------- analysis ------------------------
def analyse(a):
    """Masks from the sprite's own pixels: metal m, soft wood wd, lights em; plus the stats metal set."""
    al = a[..., 3] > 0; rgb = a[..., :3].astype(float); lab = lin2lab(s2l(rgb)); L = lab[..., 0]
    C = np.hypot(lab[..., 1], lab[..., 2]); h = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    mx = rgb.max(-1); mn = rgb.min(-1); s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    m0 = np.where(al, 1 - ss(.18, .32, s), 0); met0 = m0 > .5
    # lights: saturated, not orange/yellow, in a region with a bright or very saturated pixel
    emc = al & (C > .08) & ~((h > 40) & (h < 110)); lbl, n = label(emc); em = np.zeros_like(al)
    for i in range(1, n + 1):
        r = lbl == i
        if L[r].max() > .5 or C[r].max() > .18: em |= r
    # wood: warm hue band, kept only in regions that are big, dark-to-mid and smooth
    hb = ss(25, 35, h) * (1 - ss(95, 110, h))
    w0 = np.where(al & ~met0 & ~em, hb * ss(.03, .05, C) * (1 - ss(.13, .17, C)), 0)
    lbl, n = label(w0 > .5); wd = np.zeros(L.shape)
    for i in range(1, n + 1):
        r = lbl == i
        if r.sum() >= 20 and np.median(L[r]) < .46 and np.std(L[r]) < .115: wd[r] = w0[r]
    acc = wd > .5
    nbw = np.nansum(nb(acc.astype(float), 1), 0) > 0
    dg = al & ~met0 & ~em & (L < .25) & (hb > .5) & (C > .02) & nbw & ~acc; wd = np.where(dg, 1.0, wd)
    # metal fill: low-chroma pixel mostly surrounded by metal joins the metal
    nmet = np.nansum(nb(met0.astype(float), 1), 0) - met0
    fill = al & ~met0 & ~em & (wd <= .5) & (C < .08) & (nmet >= 5)
    m = np.where(fill, 1.0, m0); mstat = m > .5
    # wood shadows: a dark pixel goes to whichever of wood core / lit metal is nearer through dark pixels (<=3 px, tie = metal)
    core0 = wd > .5; amb = al & (m > .5) & ~em & (L < WSL) & ((hb > .5) | (C < .03)); seedM = al & (m > .5) & ~amb
    dW = np.full(L.shape, 99); dM = np.full(L.shape, 99); dW[core0] = 0; dM[seedM] = 0
    for it in range(1, 4):
        for dd in (dW, dM):
            fr = np.nansum(nb((dd == it - 1).astype(float), 1), 0) > 0; dd[amb & fr & (dd == 99)] = it
    tow = amb & (dW < dM) & (dW <= 3); wd = np.where(tow, 1.0, wd); m = np.where(tow, 0.0, m)
    # wood feather: solid core, soft 1-2 px falloff into non-metal pixels only, then 3x3 smooth
    core = wd > .5; ok = al & (m <= .5) & ~em
    d1 = (np.nansum(nb(core.astype(float), 1), 0) > 0) & ~core
    d2 = (np.nansum(nb((core | d1).astype(float), 1), 0) > 0) & ~core & ~d1
    w = np.where(core, 1.0, np.where(d1, WF1, np.where(d2, WF2, 0.0))) * ok
    wf = np.nanmean(nb(np.where(ok, w, np.nan), 1), 0); wf = np.where(ok, np.nan_to_num(wf), 0)
    wd_soft = np.where(core, np.maximum(wf, .75), wf) * ok
    return dict(al=al, lab=lab, L=L, C=C, m=m, wd=wd_soft, em=em, core=core, mstat=mstat)

# ---------------------------------------------------------------- glossy panels (F13) -------------
GLOSSY = False       # on mostly-dark (accent) guns, a large smooth lit area is a glossy panel, not a lit strip
PMIN = 300           # smallest glossy panel, in pixels
PE = .012            # its mean detail energy must be below this (mean |L - 3x3 mean| over 5x5)
def glossy_panels(L, metal, k, A, info=None):
    """The accent rule tints small lit strips on dark guns strongly and the body lightly. A big, smooth lit area
    (one curved reflection) is body metal catching light, not a strip: it and its 3 px soft rim go to the body class,
    so the whole panel gets the same treatment as the metal around it. Elsewhere k is returned unchanged."""
    hits = []
    if A > 0:
        dev = np.abs(L - np.nanmean(nb(np.where(metal, L, np.nan), 1), 0))
        e = np.nan_to_num(np.nanmean(nb(np.where(metal, dev, np.nan), 2), 0), nan=1)
        lbl, n = label(metal & (k > .5)); P = np.zeros(L.shape, bool)
        for i in range(1, n + 1):
            r = lbl == i
            if r.sum() >= PMIN and e[r].mean() < PE: P |= r; hits.append((int(r.sum()), round(float(e[r].mean()), 4)))
        if hits:
            for _ in range(3): P |= (np.nansum(nb(P.astype(float), 1), 0) > 0) & metal & (k > .02) & (k <= .5)
            k = k * (1 - A * P)
    if info is not None: info['panels'] = hits
    return k

# ---------------------------------------------------------------- the tint ------------------------
SMOOTHK = True       # F14: one smooth surface never gets split between the light and dark treatments
SD, SMIN, SMIX = .035, 40, .10   # smooth step (L per px), smallest surface (px), least share of the minority class
def surfaces(L, metal):
    """Label smooth surfaces: metal pixels joined through 4-neighbour steps smaller than SD. Real edges in the
    art (bigger steps) separate surfaces."""
    H, W = L.shape; lab = np.where(metal, np.arange(H * W).reshape(H, W), -1)
    cy = metal[1:] & metal[:-1] & (np.abs(L[1:] - L[:-1]) < SD); cx = metal[:, 1:] & metal[:, :-1] & (np.abs(L[:, 1:] - L[:, :-1]) < SD)
    while True:
        o = lab.copy()
        m = np.minimum(lab[1:], lab[:-1]); lab[1:] = np.where(cy, m, lab[1:]); lab[:-1] = np.where(cy, np.minimum(lab[:-1], lab[1:]), lab[:-1])
        m = np.minimum(lab[:, 1:], lab[:, :-1]); lab[:, 1:] = np.where(cx, m, lab[:, 1:]); lab[:, :-1] = np.where(cx, np.minimum(lab[:, :-1], lab[:, 1:]), lab[:, :-1])
        if (o == lab).all(): return lab
def smooth_class(L, k, metal, info=None):
    """A surface whose own smooth gradient crosses the light/dark split gets one class value (its mean), so the
    treatment cannot change in the middle of it and the lighting cannot run backwards."""
    lab = surfaces(L, metal); k = k.copy(); hits = []
    for v in np.unique(lab[lab >= 0]):
        r = lab == v; n = int(r.sum())
        if n < SMIN: continue
        hi = float((k[r] > .5).mean())
        if min(hi, 1 - hi) >= SMIX: km = float(k[r].mean()); k[r] = km; hits.append((n, round(hi, 2)))
    if info is not None: info['surfaces'] = hits
    return k

def tint(im, mat, info=None):
    """Return a tinted copy of an RGBA PIL image. mat None / 'Iron' / 'Steel' -> unchanged."""
    if mat in (None, 'Iron', 'Steel'): return im
    Lmin, Lmax, gam, h0, h1, h2, Cpk, tp, f, ew, hc, Cc, hpat = MT[mat]
    a = np.array(im.convert('RGBA')); M = analyse(a)
    al, lab, L, C, m, wd, em, mstat = M['al'], M['lab'], M['L'], M['C'], M['m'], M['wd'], M['em'], M['mstat']
    metal = m > .5
    if mstat.sum() < 8: return im                                      # nothing metal to tint
    def mmean(r): mu = np.nanmean(nb(np.where(metal, L, np.nan), r), 0); return np.where(np.isnan(mu), L, mu)
    Lm = L[mstat]; g = np.clip(.70 / np.percentile(Lm, 90), .85, 1.25)  # tone gain
    D = float(np.mean(Lm < .25)); A = ss(.52, .60, D)                  # accent mode: mostly-dark guns
    base = mmean(1); detail = L - base; t = np.clip(base * g, 0, 1); tm = t[mstat]
    tb, eta = otsu_eta(tm); tb = np.clip(tb, np.percentile(tm, 40), np.percentile(tm, 75)); tu = np.percentile(tm, 85)
    tau = tu + (tb - tu) * ss(.45, .70, eta) * (1 - A)                 # light/dark class split
    k = np.where(al, np.nan_to_num(np.nanmedian(nb(np.where(al, ss(tau - KW, tau + KW, t), np.nan), 1), 0)), 0)
    if GLOSSY: k = glossy_panels(L, metal, k, A, info)
    if SMOOTHK: k = smooth_class(L, k, metal, info)
    c = np.clip((L - mmean(2)) / .08, -1, 1); edge = ss(.3, 1, c); cav = ss(.3, 1, -c) * ss(.25, .5, t) * (1 - A)
    Lmat = Lmin + (Lmax - Lmin) * t ** gam + detail + .06 * edge * k - .04 * cav
    kk = 1.0 if MONO else k
    Lmat = Lmat - A * kk * .5 * np.maximum(Lmat - .50, 0)               # accent: lit metal stays mid-tone
    if mat == 'Daedric':   # one red family: deep crimson in darks, reddish smoke in lights, nothing light is bright red
        Lmat = Lmat * (1 - DK * ss(.22, .50, t) * kk)
        Ls = np.nanmean(nb(np.where(metal, Lmat, np.nan), 1), 0); Ls = np.where(np.isnan(Ls), Lmat, Ls)
        up = np.maximum(ss(DL0, DL1, Ls), ss(DL0, DL1, Lmat)); Cd = np.minimum(DC, DR * Ls) * (1 - up) + DS * up
        sig = ab(Cd, DH0 + (DH1 - DH0) * up); comp = sig
    else:
        hump = np.where(t < tp, .3 + .7 * ss(0, tp, t), 1 + (f - 1) * ss(tp, 1, t) * (1 - A))
        hs = np.where(t < tp, h0 + arc(h1 - h0) * np.clip(t / tp, 0, 1), h0 + arc(h1 - h0) + arc(h2 - h1) * np.clip((t - tp) / (1 - tp), 0, 1))
        sig = ab(Cpk * hump * (1 + ew * edge), hs); comp = ab(np.full_like(t, Cc), np.full_like(t, hc))
    pat = ab(np.full_like(t, .04), np.full_like(t, hpat))
    AB = comp * (1 - k[..., None]) + sig * k[..., None]; AB = AB + (pat - AB) * (.3 * cav)[..., None]; AB = AB + .5 * lab[..., 1:]
    mo = float(L[metal].mean()); mt = float(np.clip(Lmat, 0, 1)[metal].mean()); ex = mt - mo - BC
    if ex > 0: Lmat = Lmat * (mt - BK * ex) / mt                       # F11: far brighter than the original -> dim a little
    S = (1 - .8 * A) + .8 * A * k; w = (m * S)[..., None]
    o = lab * (1 - w) + np.concatenate([np.clip(Lmat, 0, 1)[..., None], AB], -1) * w
    wh, wc, wl = WD[mat]; Lo = o[..., 0]; Co = np.hypot(o[..., 1], o[..., 2]); ho = np.degrees(np.arctan2(o[..., 2], o[..., 1]))
    wood = np.concatenate([(Lo * wl)[..., None], ab(Co * wc, ho + .8 * arc(wh - ho))], -1); o = o + (wood - o) * (.7 * wd)[..., None]
    if mat in LIGHT: o[em] = np.c_[L[em], ab(C[em], np.full(em.sum(), LIGHT[mat]))]
    b = a.copy(); b[al, :3] = np.floor(l2s(np.clip(gamut(o[al]), 0, 1)) + .5).astype(np.uint8)
    if info is not None: info.update(D=D, A=float(A), eta=float(eta), metal=int(metal.sum()), wood=int(M['core'].sum()), lights=int(em.sum()))
    return Image.fromarray(b, 'RGBA')

# ---------------------------------------------------------------- Doom PNG with grAb offsets ------
def load_png(p):
    """Load a Doom PNG, keeping only standard chunks; returns (RGBA image, (x, y) grAb offset or None)."""
    b = open(p, 'rb').read(); o = b[:8]; i = 8; off = None
    while i < len(b):
        n = struct.unpack('>I', b[i:i + 4])[0]; t = b[i + 4:i + 8]
        if t == b'grAb': off = struct.unpack('>ii', b[i + 8:i + 16])
        if t in (b'IHDR', b'PLTE', b'tRNS', b'IDAT', b'IEND'): o += b[i:i + 12 + n]
        i += 12 + n
    return Image.open(io.BytesIO(o)).convert('RGBA'), off

# ---------------------------------------------------------------- sheets --------------------------
def _font(bold=False):
    try: return ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', 14)
    except OSError: return ImageFont.load_default()
def sheet(rows, fn, bg=(128, 128, 128), z=1, title=''):
    """rows: list of (name, RGBA image). Columns: Original, Iron/Steel, then the 8 materials."""
    cols = ['Original', 'Iron / Steel'] + MATERIALS
    fb = _font(True); fg = (235, 235, 235) if bg[0] < 80 else (20, 20, 20)
    cw = max(im.size[0] for _, im in rows) * z + 12; LW = 170; HH = 50
    hs = [im.size[1] * z + 10 for _, im in rows]
    S = Image.new('RGB', (LW + cw * (len(cols) - 1), HH + sum(hs)), bg); d = ImageDraw.Draw(S)
    d.text((8, 6), title, font=fb, fill=fg)
    for c, hd in enumerate(cols[1:]): d.text((LW + c * cw + 6, 28), 'Original (= Iron / Steel)' if c == 0 else hd, font=fb, fill=fg)
    y = HH
    for (n, im), h in zip(rows, hs):
        d.text((8, y + h // 2 - 8), n, font=fb, fill=fg)
        for c, mat in enumerate([None] + MATERIALS):
            v = tint(im, mat); v = v.resize((v.size[0] * z, v.size[1] * z), Image.NEAREST)
            S.paste(v, (LW + c * cw + 6, y + (h - v.size[1]) // 2), v)
        y += h
    S.save(fn); print('wrote', fn, S.size)

# ---------------------------------------------------------------- DRLA first-person demo ----------
DEMO = ['RLPistol', 'RLShotgun', 'RLCombatShotgun', 'RLHuntingShotgun', 'RLChainsaw', 'RLRocketLauncher', 'RLPlasmaRifle',
        'RLBFG9000', 'RLUzi', 'RLCombatPistol', 'RLHandcannon', 'RLAssaultShotgun', 'RLMinigun', 'RLLaserRifle',
        'RLNuclearPlasmaRifle', 'RLMissileLauncher', 'RLBlaster', 'RLSniperRifle', 'RLElephantGun', 'RLDoubleShotgun']
def drla_ready_sprites(root):
    """Map weapon class -> its first-person Ready sprite path, from the DECORATE in actors/weapons."""
    png = {}
    for dp, _, fs in os.walk(os.path.join(root, 'sprites')):
        for f in fs:
            if f.lower().endswith('.png'): png.setdefault(f[:-4].upper(), os.path.join(dp, f))
    ready, tags = {}, {}
    for dp, _, fs in os.walk(os.path.join(root, 'actors', 'weapons')):
        for f in fs:
            t = open(os.path.join(dp, f), errors='ignore').read()
            for mm in re.finditer(r'ACTOR\s+(\w+)\s*:\s*(\w+)[^{]*\{(.*?)\n\}', t, re.S | re.I):
                n, body = mm.group(1), mm.group(3)
                tg = re.search(r'Tag\s+"([^"]+)"', body)
                if tg: tags.setdefault(n, tg.group(1))
                r = re.search(r'\n\s*Ready:\s*\n(.*?)(?:\n\s*Goto Ready|\n\s*Loop|\n\s*Stop)', body, re.S | re.I)
                if not r: continue
                for l in r.group(1).splitlines():
                    q = re.match(r'\s*"?([A-Z0-9]{4})"?\s+"?([A-Z])[A-Z]*"?\s', l)   # "NSAW CD 4": first frame
                    if q and q[1] != 'TNT1' and (q[1] + q[2] + '0') in png: ready[n] = png[q[1] + q[2] + '0']; break
    return ready, tags
def demo(root, out):
    os.makedirs(out, exist_ok=True)
    ready, tags = drla_ready_sprites(root)
    rows = []
    for n in DEMO:
        if n not in ready: print('no ready sprite for', n); continue
        im, _ = load_png(ready[n]); bb = im.getbbox(); im = im.crop(bb) if bb else im
        rows.append((tags.get(n, n).replace(' [Pickup]', ''), im))
    title = 'Material tint F11 on first-person weapon sprites (Ready frame). Iron and Steel are untinted.'
    half = (len(rows) + 1) // 2
    for i, part in enumerate((rows[:half], rows[half:])):
        sheet(part, os.path.join(out, f'fpv_F11_grey_{i + 1}.png'), z=1, title=title + f'  ({i + 1}/2)')
    sheet(rows[:half], os.path.join(out, 'fpv_F11_dark_1.png'), bg=(52, 50, 48), z=1, title=title + '  dark background')
    return rows

if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('demo'); p.add_argument('--drla', default=r'D:\dev\DoomDaggerfall\GameMods\ExtractedData\DoomRL_Arsenal_1.1.5'); p.add_argument('--out', default=os.path.join(here, 'tint-preview'))
    p = sp.add_parser('tint'); p.add_argument('inp'); p.add_argument('material', choices=MATERIALS); p.add_argument('outp')
    p = sp.add_parser('sheet'); p.add_argument('inp', nargs='+'); p.add_argument('--out', required=True); p.add_argument('--zoom', type=int, default=1)
    A_ = ap.parse_args()
    if A_.cmd == 'demo': demo(A_.drla, A_.out)
    elif A_.cmd == 'tint':
        im, off = load_png(A_.inp); tint(im, A_.material).save(A_.outp); print('wrote', A_.outp, '(grAb offset', off, 'not written back)')
    else:
        sheet([(os.path.basename(f), load_png(f)[0]) for f in A_.inp], A_.out, z=A_.zoom, title='Material tint F11')
