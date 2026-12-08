"""Reference output of the final Python method (final/), for the exact C++ port check (-ddtinttest).
usage: python port_ref.py OUTDIR [--only NAME,...] [--part I/N]
Writes, per gun, OUTDIR/<Gun>/gun.txt, LUMP.in.rgba (the sprite as loaded) and <Material>/LUMP.ref.rgba (the converted
sprite, same size). gun.txt: 'conv normal|nano|nanotint', 'glint 0|1', 'glow 0|1', then one line per frame:
'frame LUMP W H GRABX GRABY normal|firing PRE' (PRE '-' for normal frames), then 'gc LUMP' per normal frame (the frames
the gun colour table is built from). Keep OUTDIR outside the repo: it is derived from game data."""
import os, re, sys, time
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')   # several parts run side by side
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'final'))
import numpy as np
import drla, method, nano, run

MATS = ['Silver', 'Elven', 'Dwarven', 'Mithril', 'Adamantium', 'Ebony', 'Orcish', 'Daedric']

# alignment depends on the two frames only, not the material: cache it (same result, 8x less work)
_al = {}
_orig_align = method.align_pre_frame
def _align(F, P, gc=None):
    k = (F.tobytes(), P.tobytes(), id(gc))
    if k not in _al:
        if len(_al) > 64: _al.clear()
        _al[k] = _orig_align(F, P, gc)
    dy, dx = _al[k]; return dy.copy(), dx.copy()
method.align_pre_frame = _align

def guns():
    return sorted(n for n, (_, body) in drla.actors.items()
                  if drla.is_a(n, 'Weapon') and not n.endswith('Pickup') and 'Fist' not in n and re.search(r'\bReady\s*:', body, re.I))

def place(c, a, grab):
    """The sprite-sized box of canvas c where on_canvas put a (zeros where it fell off the canvas)."""
    out = np.zeros_like(a); y, x = drla.OY - grab[1], drla.OX - grab[0]
    ys, xs, ye, xe = max(y, 0), max(x, 0), min(y + a.shape[0], drla.H0), min(x + a.shape[1], drla.W0)
    if ye > ys and xe > xs: out[ys - y:ye - y, xs - x:xe - x] = c[ys:ye, xs:xe]
    return out

def do_gun(n, out):
    seq = drla.frame_sequence(drla.actors[n][1])
    if not seq: return 'no frames'
    pairs, normal = run.firing_pairs(seq)
    is_nano = 'nano' in n.lower() and n not in run.NOT_NANO
    glint = n in method.GLINT_GUNS
    nano_tint = is_nano and glint
    if nano_tint: is_nano = False
    method.SPECK_KEEP = method.TINTED_GLINTS = glint
    pre = {}
    for k, p in pairs: pre.setdefault(k, p)          # a firing frame with two pre-shot frames: the first pair
    frames = list(dict.fromkeys(k for k, _ in seq))
    d = os.path.join(out, n); os.makedirs(d, exist_ok=True)
    src = {k: drla.load(k) for k in frames}
    lines = [f'conv {"nanotint" if nano_tint else "nano" if is_nano else "normal"}', f'glint {int(glint)}', f'glow {int(n in method.GLOW_MAP_GUNS)}']
    for k in frames:
        a, grab = src[k]
        a.tofile(os.path.join(d, k + '.in.rgba'))
        lines.append(f'frame {k} {a.shape[1]} {a.shape[0]} {grab[0]} {grab[1]} {"firing" if k in pre else "normal"} {pre.get(k, "-")}')
    lines += [f'gc {k}' for k in normal]
    open(os.path.join(d, 'gun.txt'), 'w').write('\n'.join(lines) + '\n')
    gc = drla.gun_colour_table(normal) if pre else None
    for mat in MATS:
        md = os.path.join(d, mat); os.makedirs(md, exist_ok=True)
        for k in frames:
            a, grab = src[k]; c = drla.on_canvas(a, grab)
            if is_nano: r = nano.convert(c, mat)
            elif k in pre:
                r = method.tint_firing_for(n, c, drla.on_canvas(*src[pre[k]]), mat, gc)
                if nano_tint: r = nano.convert(r, mat)
            else:
                r = method.tint_normal(c, mat)
                if nano_tint: r = nano.convert(r, mat)
            place(r, a, grab).tofile(os.path.join(md, k + '.ref.rgba'))
    return f'{len(frames)} frames, {len(pre)} firing'

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    part = tuple(map(int, sys.argv[sys.argv.index('--part') + 1].split('/'))) if '--part' in sys.argv else (0, 1)
    gl = [n for n in guns() if not only or n in only]
    for i, n in enumerate(gl):
        if i % part[1] != part[0]: continue
        t = time.perf_counter()
        try: msg = do_gun(n, out)
        except Exception as e: msg = f'ERROR {e!r}'
        print(f'{n}: {msg} ({time.perf_counter() - t:.0f} s)', flush=True)
