"""Recolour check of the UZDoom converter's output. Run -ddtinttest on a port_ref.py folder first: it writes the engine's
converted frames as <Gun>/<Material>/LUMP.new.rgba. Then:
  python recolour_check.py REFDIR OUTDIR
writes OUTDIR/<Gun>.png (every frame: original, then the 8 tinted materials) and OUTDIR/flagged.txt. A tinted frame is
flagged when fewer than 5% of its opaque pixels differ from the original by more than 4/255 on any channel. Nano guns
(only the teal colours change) are judged on their teal pixels only. Keep OUTDIR outside the repo (derived from game data)."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'final'))
MATS = ['Silver', 'Elven', 'Dwarven', 'Mithril', 'Adamantium', 'Ebony', 'Orcish', 'Daedric']

def teal(a):
    """nano.convert's teal weight > 0 (hue 160-250, chroma > .015) on opaque pixels."""
    import method; f14 = method.f14
    lab = f14.lin2lab(f14.s2l(a[..., :3].astype(float))); C = np.hypot(lab[..., 1], lab[..., 2])
    h = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    return (a[..., 3] > 0) & (h > 160) & (h < 250) & (C > .015)

def main(ref, out):
    os.makedirs(out, exist_ok=True); flagged = []; checked = 0
    for gun in sorted(os.listdir(ref)):
        g = os.path.join(ref, gun, 'gun.txt')
        if not os.path.exists(g): continue
        lines = open(g).read().split('\n'); nano = 'conv nano' in lines
        frames = [l.split() for l in lines if l.startswith('frame ')]
        rows = []
        for f in frames:
            k, w, h = f[1], int(f[2]), int(f[3])
            a = np.fromfile(os.path.join(ref, gun, k + '.in.rgba'), np.uint8).reshape(h, w, 4); row = [a]
            sel = teal(a) if nano else a[..., 3] > 0
            for m in MATS:
                p = os.path.join(ref, gun, m, k + '.new.rgba')
                if not os.path.exists(p): row.append(np.zeros_like(a)); continue
                b = np.fromfile(p, np.uint8).reshape(h, w, 4); row.append(b)
                if m == 'Orcish' and nano: continue     # nano: Orcish keeps its colours (no energy hue)
                n = int(sel.sum()); checked += 1
                if not n: continue
                moved = (np.abs(b[..., :3].astype(int) - a[..., :3]).max(-1) > 4)[sel].mean()
                if moved < .05: flagged.append(f'{gun} {k} {m}: {moved * 100:.1f}% of {"teal" if nano else "opaque"} px recoloured')
            rows.append(np.concatenate([np.pad(r, ((2, 2), (2, 2), (0, 0))) for r in row], 1))
        if rows:
            W = max(r.shape[1] for r in rows)
            sheet = np.concatenate([np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0))) for r in rows], 0)
            bg = Image.new('RGBA', (sheet.shape[1], sheet.shape[0]), (90, 90, 90, 255))
            bg.alpha_composite(Image.fromarray(sheet, 'RGBA')); bg.convert('RGB').save(os.path.join(out, gun + '.png'))
    open(os.path.join(out, 'flagged.txt'), 'w').write('\n'.join(flagged) + '\n')
    print(f'{checked} tinted frames checked, {len(flagged)} flagged; sheets in {out}')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
