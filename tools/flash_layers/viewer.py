"""Every ammo flash on every shell and bullet gun, on the normal gun and on an Ebony one, in one page for reviewing (viewer.html is the page's template).
usage: python viewer.py OUTDIR [--only NAME,...]      then open OUTDIR/index.html
Output shows game art: keep OUTDIR outside the repo."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import sprites as S, decompose as D, ammo_fx as A
from check_all import flags

MIN_FLASH = 50      # px: firing frames with less flash than this (belts, recoil poses) look the same with every ammo

METALS = {'Normal': None, 'Ebony': 'Ebony'}      # the gun's own metal; Ebony stands for the dark ones (owner)


def takes_ammo_types(name):
    """Guns fed by shells or bullets. Owner: no rockets, energy or nano weapons, and the plasmatic
    shrapnel shotguns count as energy."""
    fed = {str(S.prop(name, rf'Weapon\.AmmoType{i}\s+"?(\w+)')).lower() for i in ('1?', '2')}
    return bool(fed & {'clip', 'shell'}) and not name.startswith(('RLNano', 'RLPlasmatic'))


def title(name):
    tag = S.prop(name, r'^\s*Tag\s+"([^"]+)"')
    return re.sub(r'\\c(\[.*?\]|.)', '', tag) if tag else name.removeprefix('RL')


def render(job):
    """One gun -> a strip image per firing frame and gun metal (one cell per ammo), and its entry for the page."""
    name, out = job
    try:
        frames, gun_colours = D.decompose_gun(name)
        shots = [(k, d, flags(D.checks(d, F, gun_colours))) for k, _, F, d in frames if (d.flash[..., 3] > 0).sum() >= MIN_FLASH]
        entry = dict(name=name, title=title(name), tags=A.tags(name), frames=[], plain=len(frames) - len(shots))
        if not shots: return entry
        decomps = {k: d for k, _, _, d in frames}
        rows = [(k, m, d, fl) for k, d, fl in shots for m in METALS]
        cells = S.crop_all([A.draw(decomps, k, a, name, METALS[m]) for k, m, _, _ in rows for a in A.AMMO])
        entry['h'], entry['w'] = cells[0].shape[:2]; n = len(A.AMMO)
        for i, (k, m, d, fl) in enumerate(rows):
            file = f'{name}_{k}_{m}.png'.replace('\\', '_').replace('[', '_').replace(']', '_')
            Image.fromarray(np.concatenate(cells[i * n:(i + 1) * n], 1)).save(os.path.join(out, 'img', file))
            entry['frames'].append(dict(file=file, id=k, metal=m, flags=fl, flash=int((d.flash[..., 3] > 0).sum())))
        return entry
    except Exception as e:
        return dict(name=name, title=title(name), frames=[], error=repr(e))


def main():
    out, t0 = sys.argv[1], time.time(); os.makedirs(os.path.join(out, 'img'), exist_ok=True)
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    names = [n for n in S.guns() if takes_ammo_types(n) and (not only or n in only)]
    guns = list(S.parallel(render, [(n, out) for n in names]))
    data = dict(ammo=list(A.AMMO), guns=sorted(guns, key=lambda g: g['title']),
                excluded=sorted(title(n) for n in S.guns() if not takes_ammo_types(n)))
    page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'viewer.html'), encoding='utf-8').read()
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page.replace('/*DATA*/null', json.dumps(data).replace('</', '<\\/')))
    for g in guns:
        if not g['frames']: print(g['name'], g.get('error', 'no flash to change'))
    print(f"{len(guns)} guns, {sum(len(g['frames']) for g in guns)} rows x {len(A.AMMO)} ammos, {time.time() - t0:.0f}s")


if __name__ == '__main__':
    main()
