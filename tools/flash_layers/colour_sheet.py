"""Review sheets for flash colour and size together: one firing frame per gun, a row per colour, a column per size.
usage: python colour_sheet.py OUTDIR NAME[,NAME...] [--sizes .6,.8,1,1.2,1.5] [--colours original,gold,...] [--frame N]
Sheets show game art: keep OUTDIR outside the repo."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprites as S, decompose as D, resize as R, recolour as C


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def best_frame(frames):
    """The firing frame with the most flash pixels (the one that shows colour and size best)."""
    return max(frames, key=lambda f: (f[3].flash[..., 3] > 0).sum())


def main():
    out, names = sys.argv[1], sys.argv[2].split(',')
    sizes = [float(x) for x in arg('--sizes', '.6,.8,1,1.2,1.5').split(',')]
    colours = arg('--colours', ','.join(C.PRESETS)).split(',')
    os.makedirs(out, exist_ok=True)
    for n in names:
        frames, _ = D.decompose_gun(n, limit=8)
        if not frames: print(n, 'no firing frames'); continue
        k, pre, F, d = frames[int(arg('--frame', -1))] if '--frame' in sys.argv else best_frame(frames)
        resized = {sz: R.resize_flash(d, sz) for sz in sizes}
        rows = []
        for col in colours:
            ims, lbs = [], []
            for sz in sizes:
                fl, kept = resized[sz]
                f2, h2, c2 = C.recolour(d, fl, col)
                ims.append(C.rebuild(d, min(kept, 1.0), f2, h2, c2)); lbs.append(f'{col} {sz:.0%}')
            rows.append(S.row(S.crop_all(ims), lbs))
        S.sheet(rows, f'{n} {k} ({d.kind}) - flash colour x size (tools/flash_layers)').save(os.path.join(out, n + '.png'))
        print(n, k, d.kind, flush=True)


if __name__ == '__main__':
    main()
