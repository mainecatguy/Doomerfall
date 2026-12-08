"""Nano weapon converter (owner, 2026-12-07): no other effects at all. Only the teal colours change hue, to the
material's energy colour; each pixel keeps its own lightness and colour strength (chroma).
usage: python nano.py OUTDIR NAME,NAME,...   (every gun: idle frame + up to 2 firing frames, original + each material)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, drla
import method
f14 = method.f14
ENERGY_HUE = {'Silver': 200, 'Elven': 354, 'Dwarven': 250, 'Mithril': 155, 'Adamantium': 75, 'Ebony': 235, 'Daedric': 305}  # F14 light hues; Orcish/Iron/Steel unchanged
TEAL = (160, 175, 235, 250)   # OKLab hue: fully teal between 175 and 235, soft edges to 160 and 250
GREY = (.015, .03)            # below this chroma a pixel is grey, not teal

def convert(a, mat):
    if mat not in ENERGY_HUE: return a.copy()
    al = a[..., 3] > 0; lab = f14.lin2lab(f14.s2l(a[..., :3].astype(float)))
    C = np.hypot(lab[..., 1], lab[..., 2]); h = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    w = f14.ss(TEAL[0], TEAL[1], h) * (1 - f14.ss(TEAL[2], TEAL[3], h)) * f14.ss(GREY[0], GREY[1], C) * al
    hn = h + w * f14.arc(ENERGY_HUE[mat] - h)
    out = np.concatenate([lab[..., :1], f14.ab(C, hn)], -1)
    b = a.copy(); m = w > 0
    b[m, :3] = np.floor(f14.l2s(np.clip(f14.gamut(out[m]), 0, 1)) + .5).astype(np.uint8)
    return b

MATS = ['Silver', 'Elven', 'Dwarven', 'Mithril', 'Adamantium', 'Ebony', 'Daedric']
if __name__ == '__main__':
    import run
    out, names = sys.argv[1], sys.argv[2].split(','); os.makedirs(out, exist_ok=True)
    for n in names:
        seq = drla.frame_sequence(drla.actors[n][1]); pairs, normal = run.firing_pairs(seq)
        frames = normal[:1] + [k for k, _ in pairs[:2]]; rows = []
        for k in frames:
            a = drla.on_canvas(*drla.load(k))
            rows.append(drla.row(drla.crop_all([a] + [convert(a, m) for m in MATS]), [k] + MATS))
        drla.sheet(rows, f'{n} - nano converter (teal -> energy colour, nothing else)').save(os.path.join(out, n + '.png')); print(n, flush=True)
