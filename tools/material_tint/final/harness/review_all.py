"""Review pass over every gun: per gun, every normal frame and every firing frame, original + all 8 materials,
through the main converter exactly as run.py does it (split / glow map / nano / glint guns).
usage: python review_all.py OUT WORKER NWORKERS     render guns WORKER, WORKER+N, ... into OUT/guns/
       python review_all.py OUT --pages K            combine OUT/guns/*.png into pages of K guns"""
import os, re, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import numpy as np

MATS = ['Silver', 'Elven', 'Dwarven', 'Mithril', 'Adamantium', 'Ebony', 'Orcish', 'Daedric']

def guns_list():
    import drla, run
    guns = sorted(n for n, (_, body) in drla.actors.items()
                  if drla.is_a(n, 'Weapon') and not n.endswith('Pickup') and 'Fist' not in n and re.search(r'\bReady\s*:', body, re.I))
    out, done = [], {}
    for n in guns:
        seq = drla.frame_sequence(drla.actors[n][1])
        if not seq: continue
        pairs, normal = run.firing_pairs(seq)
        sig = tuple(sorted(set(k for k, _ in pairs))) or tuple(sorted(set(normal))[:4])
        if sig in done or not normal: continue
        done[sig] = n; out.append((n, pairs, normal))
    return out

def crop_all(imgs):
    m = np.zeros(imgs[0].shape[:2], bool)
    for i in imgs: m |= i[..., 3] > 0
    if not m.any(): return [i[:1, :1] for i in imgs]
    ys, xs = np.nonzero(m); return [i[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for i in imgs]

def render(n, pairs, normal):
    """Every frame of the gun: each normal frame, then each firing frame; original + 8 materials per row."""
    import drla, method, nano, fast
    method.SPECK_KEEP = method.TINTED_GLINTS = n in method.GLINT_GUNS
    is_nano = 'nano' in n.lower(); nano_tint = is_nano and n in method.GLINT_GUNS
    tag = ' - nano converter' if is_nano and not nano_tint else ''
    tag += ' - glow map' if n in method.GLOW_MAP_GUNS else ''
    tag += ' - speck fix + tinted glints' if n in method.GLINT_GUNS else ''
    names = list(dict.fromkeys(list(normal) + [k for k, _ in pairs] + [p for _, p in pairs]))
    full = {k: drla.on_canvas(*drla.load(k)) for k in names}; sy, sx = fast.crop_box(list(full.values()))
    C = {k: v[sy, sx].copy() for k, v in full.items()}
    gc = drla.gun_colour_table(normal); rows = []
    def idle(c, m):
        if is_nano and not nano_tint: return nano.convert(c, m)
        t = method.tint_normal(c, m); return nano.convert(t, m) if nano_tint else t
    for k in normal:
        a = C[k]; rows.append(drla.row(crop_all([a] + [idle(a, m) for m in MATS]), [k] + MATS, z=1))
    for k, pre in pairs:
        F, P = C[k], C[pre]; ims = [F]
        for m in MATS:
            if is_nano and not nano_tint: ims.append(nano.convert(F, m)); continue
            T = method.tint_firing_for(n, F, P, m, gc); ims.append(nano.convert(T, m) if nano_tint else T)
        rows.append(drla.row(crop_all(ims), [f'FIRE {k}'] + MATS, z=1))
    tag += f' - {len(normal)} normal + {len(pairs)} firing frames'
    return drla.sheet(rows, n + tag)

def pages(out, k):
    files = sorted(glob.glob(os.path.join(out, 'guns', '*.png')))
    os.makedirs(os.path.join(out, 'pages'), exist_ok=True)
    for p in range(0, len(files), k):
        ims = [Image.open(f) for f in files[p:p + k]]
        s = Image.new('RGBA', (max(i.width for i in ims), sum(i.height for i in ims) + 4 * len(ims)), (25, 25, 25, 255)); y = 0
        for i in ims: s.paste(i, (0, y)); y += i.height + 4
        s.convert('RGB').save(os.path.join(out, 'pages', f'page_{p // k + 1:02d}.png'))
    print(len(files), 'guns,', (len(files) + k - 1) // k, 'pages')

if __name__ == '__main__':
    out = sys.argv[1]
    if sys.argv[2] == '--pages': pages(out, int(sys.argv[3])); sys.exit()
    w, nw = int(sys.argv[2]), int(sys.argv[3]); os.makedirs(os.path.join(out, 'guns'), exist_ok=True)
    gl = guns_list()
    for i, (n, pairs, normal) in enumerate(gl):
        if i % nw != w: continue
        dst = os.path.join(out, 'guns', f'{i + 1:03d}_{n}.png')
        if os.path.exists(dst): continue
        try: render(n, pairs, normal).convert('RGB').save(dst); print(i + 1, n, flush=True)
        except Exception as e: print(i + 1, n, 'ERROR', repr(e), flush=True)
