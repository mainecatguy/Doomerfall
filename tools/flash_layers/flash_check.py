"""Parity check of the game's ammo flashes (UZDoom/src/dd_flash.cpp) against this Python, the reference: every firing frame of
every shell and bullet gun, with all ten ammos, untinted and in all eight metals. Counts differing pixels.

usage: python flash_check.py WORKDIR [--only A,B] [--keep] [--build]
       python flash_check.py WORKDIR --page-from-game OUTDIR
  --build  compiles flash_check.exe into WORKDIR first (VS 2026 x64 tools)
  --review OUTDIR  also writes a page of the engine's frames to OUTDIR/index.html (viewer.html): every gun's firing frames
           with all ten ammos, in the gun's own look and all eight metals (frames under 50 flash px are left out, as there)
  --page-from-game OUTDIR  the same page from the game's own frames: the LUMP.game files uzdoom.exe -ddflashtest WORKDIR
           wrote after a --keep run (flash_engine_run.py)
Per gun, WORKDIR/<gun>/ gets the canvases the game would read (normal and firing frames), the gun colour table and the
reference frames; flash_check.exe recomputes them and prints the differences. Output shows game art: keep WORKDIR outside
the repo. Without --keep each gun's files are deleted once checked."""
import os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import json
from PIL import Image
import sprites as S, decompose as D, ammo_fx as A
from viewer import takes_ammo_types, title, MIN_FLASH

HERE = os.path.dirname(os.path.abspath(__file__))
METALS = [None, 'Silver', 'Elven', 'Dwarven', 'Mithril', 'Adamantium', 'Ebony', 'Orcish', 'Daedric']   # ddtint order
VCVARS = r'C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat'


def canon(img):
    out = img.copy(); out[img[..., 3] == 0] = 0
    return out


def write_gun(job):
    """Inputs and reference frames of one gun. -> (gun, number of firing frames, error)."""
    name, root = job
    try:
        d = os.path.join(root, name); os.makedirs(d, exist_ok=True)
        seq = S.frame_sequence(S.actors[name][1]); pairs, normal = S.firing_pairs(seq)
        frames, gc = D.decompose_gun(name)
        lines, written = [], set()
        def put(k):
            if k not in written: S.frame(k).tofile(os.path.join(d, k + '.rgba')); written.add(k)
        for k in normal: put(k); lines.append(f'N {k}')
        seen = set()
        for k, pre in pairs:
            if k in seen: continue
            seen.add(k); put(k); put(pre); lines.append(f'F {k} {pre}')
        gc.astype(np.uint8).tofile(os.path.join(d, 'gc.bin'))
        decomps = {k: dd for k, _, _, dd in frames}
        for k, _, _, _ in frames:
            imgs = [canon(A.draw(decomps, k, a, name, m)) for a in A.AMMO for m in METALS]
            on = np.zeros(imgs[0].shape[:2], bool)
            for i in imgs: on |= i[..., 3] > 0
            ys, xs = np.nonzero(on) if on.any() else (np.array([0]), np.array([0]))
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            with open(os.path.join(d, k + '.ref'), 'wb') as f:
                np.array([x0, y0, x1 - x0, y1 - y0], np.int32).tofile(f)
                for i in imgs: np.ascontiguousarray(i[y0:y1, x0:x1]).tofile(f)
        open(os.path.join(d, 'frames.txt'), 'w').write('\n'.join(lines) + '\n')
        shots = [k for k, _, _, dd in frames if (dd.flash[..., 3] > 0).sum() >= MIN_FLASH]
        open(os.path.join(d, 'shots.txt'), 'w').write('\n'.join(shots) + '\n')
        return name, len(frames), None
    except Exception as e:
        return name, 0, repr(e)


def review_entry(d, name, out, ext='.eng'):
    """The engine's frames of one gun (flash_check.exe's dump, or the game's .game) as viewer.html's strips: a row per
    firing frame and look."""
    entry = dict(name=name, title=title(name), tags=A.tags(name), frames=[], plain=0)
    for k in open(os.path.join(d, 'shots.txt')).read().split():
        raw = np.fromfile(os.path.join(d, k + ext), np.uint8)
        x0, y0, w, h = (int(v) for v in raw[:16].view(np.int32))
        cells = raw[16:].reshape(len(A.AMMO), len(METALS), h, w, 4)
        entry['h'], entry['w'] = h, w
        for j, m in enumerate(METALS):
            look = m or 'Normal'; file = f'{name}_{k}_{look}.png'
            Image.fromarray(np.concatenate(list(cells[:, j]), 1)).save(os.path.join(out, 'img', file))
            entry['frames'].append(dict(file=file, id=k, metal=look, flags=[], flash=0))
    return entry


def write_page(out, guns):
    data = dict(ammo=list(A.AMMO), guns=sorted(guns, key=lambda g: g['title']),
                excluded=sorted(title(n) for n in S.guns() if not takes_ammo_types(n)))
    page = open(os.path.join(HERE, 'viewer.html'), encoding='utf-8').read()
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page.replace('/*DATA*/null', json.dumps(data).replace('</', '<\\/')))


def page_from_game(root, out):
    os.makedirs(os.path.join(out, 'img'), exist_ok=True)
    guns = [review_entry(os.path.join(root, n), n, out, '.game') for n in sorted(os.listdir(root))
            if os.path.exists(os.path.join(root, n, 'shots.txt'))]
    write_page(out, guns)
    print(f'{len(guns)} guns, {sum(len(g["frames"]) for g in guns)} strips from the game\'s frames')


def main():
    root = os.path.abspath(sys.argv[1]); os.makedirs(root, exist_ok=True)
    if '--page-from-game' in sys.argv:
        return page_from_game(root, os.path.abspath(sys.argv[sys.argv.index('--page-from-game') + 1]))
    review = os.path.abspath(sys.argv[sys.argv.index('--review') + 1]) if '--review' in sys.argv else None
    if review: os.makedirs(os.path.join(review, 'img'), exist_ok=True)
    guns = []
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    exe = os.path.join(root, 'flash_check.exe')
    if '--build' in sys.argv:
        src = os.path.join(HERE, 'flash_check.cpp')
        cmd = f'call "{VCVARS}" >nul && cl /nologo /std:c++20 /O2 /EHsc /fp:precise "{src}" /Fo"{root}\\\\" /Fe"{exe}"'
        if subprocess.call(cmd, shell=True, cwd=root): sys.exit('build failed')
    names = [n for n in S.guns() if takes_ammo_types(n) and (not only or n in only)]
    print(f'{len(names)} guns', flush=True)
    t0, total, bad = time.time(), 0, []
    for name, nframes, err in S.parallel(write_gun, [(n, root) for n in names]):
        if err: print(f'{name}: PYTHON ERROR {err}', flush=True); bad.append(name); continue
        r = subprocess.run([exe, os.path.join(root, name), name] + ['dump'] * bool(review), capture_output=True, text=True)
        if review and not r.returncode: guns.append(review_entry(os.path.join(root, name), name, review))
        diff = sum(int(l.split()[-1]) for l in r.stdout.splitlines() if l.startswith('DIFF'))
        total += diff
        print(f'{name}: {nframes} firing frames, {diff} differing pixels' + (f' (exit {r.returncode})' if r.returncode else ''), flush=True)
        if diff or r.returncode:
            bad.append(name); print(r.stdout[-3000:], r.stderr[-2000:], flush=True)
        elif '--keep' not in sys.argv: shutil.rmtree(os.path.join(root, name))
    if review: write_page(review, guns)
    print(f'TOTAL {total} differing pixels; guns with differences: {bad or "none"}; {time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
