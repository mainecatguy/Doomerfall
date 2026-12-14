"""Review sheets for ammo flash effects (ammo_fx.AMMO): a row per firing frame, a column per ammo.
usage: python ammo_sheet.py OUTDIR NAME[,NAME...] [--ammo iron,steel,...] [--zoom 3] [--wrap N]
--wrap N: only the frame with the most flash, N ammos per line (one compact sheet for comparing every ammo).
Sheets show game art: keep OUTDIR outside the repo."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprites as S, decompose as D, ammo_fx as A


def main():
    out, names = sys.argv[1], sys.argv[2].split(',')
    ammo = sys.argv[sys.argv.index('--ammo') + 1].split(',') if '--ammo' in sys.argv else list(A.AMMO)
    z = int(sys.argv[sys.argv.index('--zoom') + 1]) if '--zoom' in sys.argv else 3
    wrap = int(sys.argv[sys.argv.index('--wrap') + 1]) if '--wrap' in sys.argv else 0
    os.makedirs(out, exist_ok=True)
    for n in names:
        frames, _ = D.decompose_gun(n, limit=8); decomps = {f[0]: f[3] for f in frames}
        if wrap:
            k, _, _, d = max(frames, key=lambda f: (f[3].flash[..., 3] > 0).sum())
            im = S.crop_all([A.draw(decomps, k, a, n) for a in ammo])
            rows = [S.row(im[i:i + wrap], ammo[i:i + wrap], z=z) for i in range(0, len(ammo), wrap)]
        else: rows = [S.row(S.crop_all([A.draw(decomps, k, a, n) for a in ammo]), [f'{k} {a}' for a in ammo], z=z)
                for k, pre, F, d in frames if (d.flash[..., 3] > 0).sum() > 50]
        S.sheet(rows, f'{n} - ammo flash effects (tools/flash_layers/ammo_fx.py)').save(os.path.join(out, n + '.png'))
        print(n, len(rows), flush=True)


if __name__ == '__main__':
    main()
