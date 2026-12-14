"""Review sheets: per firing frame, pre | fire | gun only | flash resized to each size.
usage: python sheet.py OUTDIR NAME[,NAME...] [--sizes .65,.8,1.2]
Writes OUTDIR/<gun>.png and OUTDIR/bands.tsv, and prints the band-balance summary per size.
Sheets show game art: keep OUTDIR outside the repo."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprites as S, decompose as D, resize as R


def main():
    out, names = sys.argv[1], sys.argv[2].split(',')
    sizes = [float(x) for x in sys.argv[sys.argv.index('--sizes') + 1].split(',')] if '--sizes' in sys.argv else [.65, .8, 1.2]
    os.makedirs(out, exist_ok=True); report = []
    for n in names:
        frames, _ = D.decompose_gun(n, limit=8)
        if not frames: print(n, 'no firing frames'); continue
        rows = []
        for k, pre, F, d in frames:
            ims = [d.pre_aligned, F, D.rebuild(d, 0.0, np.zeros_like(d.flash), halo=False)]
            lbs = [f'pre {pre}', f'fire {k} ({d.kind})', 'gun only']
            for sz in sizes:
                fl, kept = R.resize_flash(d, sz)
                bb = R.band_balance(d.flash, fl); report.append((n, k, sz, kept, bb))
                ims.append(D.rebuild(d, min(kept, 1.0), fl))
                lbs.append(f'{sz:.0%} ({kept:.0%} area, bands {bb:.2f})')
            rows.append(S.row(S.crop_all(ims), lbs))
        S.sheet(rows, f'{n} - flash resized (tools/flash_layers)').save(os.path.join(out, n + '.png'))
        print(n, flush=True)
    with open(os.path.join(out, 'bands.tsv'), 'w') as f:
        f.write('gun\tfire\tsize\tarea\tband_balance\n')
        for r in report: f.write('%s\t%s\t%.2f\t%.3f\t%.3f\n' % r)
    for sz in sizes:
        v = [r[4] for r in report if r[2] == sz and r[4] == r[4]]
        if v: print(f'{sz:.0%}: band balance median {np.median(v):.2f}, worst {min(v):.2f}, below .6: {sum(x < .6 for x in v)}/{len(v)}')


if __name__ == '__main__':
    main()
