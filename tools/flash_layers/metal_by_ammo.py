"""Gunflash 03 check: does the F14 analysis of the lit gun (gun_metal.lit_gun's `base`, what tint() reads) change with the ammo?
For each firing frame with light on the gun, every ammo's base is analysed; reports which of metal m, wood wd, the light/dark
class k and the whole-gun figures g (tone gain) and A (accent mode) differ between ammos.
    python tools/flash_layers/metal_by_ammo.py RLStormUzi RLSniperRifle ..."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ammo_fx, decompose, gun_metal as M
F14 = M.F14

seen = []
real_tint = M.tint
def spy(rgba, metal): seen.append(rgba.copy()); return real_tint(rgba, metal)
M.tint = spy


def figures(base):
    ys, xs = np.nonzero(base[..., 3]); a = base[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    A_ = F14.analyse(a); L, m, mstat, al = A_['L'], A_['m'], A_['mstat'], A_['al']; metal = m > .5
    if mstat.sum() < 8: return dict(m=m, wd=A_['wd'])
    def mmean(r): mu = np.nanmean(F14.nb(np.where(metal, L, np.nan), r), 0); return np.where(np.isnan(mu), L, mu)
    Lm = L[mstat]; g = np.clip(.70 / np.percentile(Lm, 90), .85, 1.25); A = F14.ss(.52, .60, float(np.mean(Lm < .25)))
    t = np.clip(mmean(1) * g, 0, 1); tm = t[mstat]
    tb, eta = F14.otsu_eta(tm); tb = np.clip(tb, np.percentile(tm, 40), np.percentile(tm, 75)); tu = np.percentile(tm, 85)
    tau = tu + (tb - tu) * F14.ss(.45, .70, eta) * (1 - A)
    k = np.where(al, np.nan_to_num(np.nanmedian(F14.nb(np.where(al, F14.ss(tau - F14.KW, tau + F14.KW, t), np.nan), 1), 0)), 0)
    if F14.GLOSSY: k = F14.glossy_panels(L, metal, k, A)
    if F14.SMOOTHK: k = F14.smooth_class(L, k, metal)
    return dict(m=m, wd=A_['wd'], k=k, g=g, A=A)


for gun in sys.argv[1:]:
    decs, _ = decompose.decompose_gun(gun)
    for frame, _pre, _F, d in decs:
        if not d.labels['light'].any(): continue
        figs = []
        for ammo in ammo_fx.AMMO:
            seen.clear(); ammo_fx.apply(d, ammo, gun, 'Daedric'); figs.append(figures(seen[-1]))
        diff = [key for key in figs[0] if any(not np.array_equal(f.get(key), figs[0].get(key)) for f in figs[1:])]
        extra = ''
        if 'g' in diff or 'A' in diff: extra = ' g %s A %s' % ([round(float(f['g']), 4) for f in figs], [round(float(f['A']), 4) for f in figs])
        if 'k' in diff: extra += ' k max diff %.4f' % max(float(np.abs(f['k'] - figs[0]['k']).max()) for f in figs[1:])
        print('%s %s: lit px %d, differs across ammos: %s%s' % (gun, frame, d.labels['light'].sum(), ','.join(diff) or 'none', extra), flush=True)
