"""Survey DRLA/DRLAX weapon sprite frames: per gun, unique first-person frames and pickup frames, sizes, pixel counts."""
import os, re, sys, json, struct
from PIL import Image

ROOTS = [r'D:\dev\DoomDaggerfall\GameMods\ExtractedData\DoomRL_Arsenal_1.1.5', r'D:\dev\DoomDaggerfall\GameMods\ExtractedData\DRLAX_1.2b']

png = {}      # frame lump name -> path
texdef = {}   # TEXTURES sprite name -> (w, h, [patch names])
actors = {}   # name -> (parent, body)
for root in ROOTS:
    for dp, _, fs in os.walk(root):
        for f in fs:
            fl = f.lower(); p = os.path.join(dp, f)
            if fl.endswith('.png') and 'sprites' in dp.lower(): png.setdefault(f[:-4].upper(), p)
            if fl.startswith('textures'):
                t = open(p, errors='ignore').read()
                for m in re.finditer(r'Sprite\s+"?(\w+)"?\s*,\s*(\d+)\s*,\s*(\d+)\s*\{(.*?)\n\}', t, re.S | re.I):
                    texdef.setdefault(m[1].upper(), (int(m[2]), int(m[3]), re.findall(r'Patch\s+"?(\w+)"?', m[4], re.I)))
    for dp, _, fs in os.walk(os.path.join(root, 'actors')):
        for f in fs:
            t = open(os.path.join(dp, f), errors='ignore').read()
            for m in re.finditer(r'^\s*ACTOR\s+(\w+)\s*(?::\s*(\w+))?[^{\n]*\s*\{(.*?)^\}', t, re.S | re.I | re.M):
                actors.setdefault(m[1], (m[2], m[3]))

def is_a(n, base):
    seen = 0
    while n and seen < 20:
        if n.lower() == base.lower(): return True
        n = actors.get(n, (None,))[0]; seen += 1
    return False

SL = re.compile(r'^\s*"?([A-Z0-9_]{4})"?\s+"?([A-Z\[\]\\^]+)"?\s+-?\d', re.I | re.M)
def frames(body):
    st = re.search(r'States\s*\{(.*)', body, re.S | re.I)
    out = set()
    if not st: return out
    for m in SL.finditer(st.group(1)):
        s = m[1].upper()
        if s in ('TNT1', '####', '----'): continue
        for c in m[2].upper(): out.add(s + c)
    return out

def lump(fr):
    for k in (fr + '0', fr + '1', fr + '8'):
        if k in png or k in texdef: return k
    return None

PATCH = []
def load(p):
    """As material_tint_F14.load_png: keep standard chunks only (some DRLA PNGs fail in Pillow otherwise)."""
    b = open(p, 'rb').read()
    if b[1:4] != b'PNG': return None
    o = b[:8]; i = 8
    while i < len(b):
        n = struct.unpack('>I', b[i:i + 4])[0]; t = b[i + 4:i + 8]
        if t in (b'IHDR', b'PLTE', b'tRNS', b'IDAT', b'IEND'): o += b[i:i + 12 + n]
        i += 12 + n
    import io
    return Image.open(io.BytesIO(o)).convert('RGBA')

def size(k):
    if k in png:
        im = load(png[k])
        if im is None:
            b = open(png[k], 'rb').read(4); w, h = struct.unpack('<hh', b); PATCH.append(k); return (w, h), None, 0
        a = im.getchannel('A'); bb = a.getbbox(); return im.size, bb, sum(1 for v in a.getdata() if v)
    w, h, _ = texdef[k]; return (w, h), None, w * h

guns = []
for n, (par, body) in actors.items():
    if not is_a(n, 'Weapon') or n.endswith('Pickup') or 'Fist' in n: continue
    if not re.search(r'\bReady\s*:', body, re.I): continue
    fpv = sorted(frames(body))
    pk = n + 'Pickup' if n + 'Pickup' in actors else None
    pkf = sorted(frames(actors[pk][1])) if pk else []
    rec = dict(gun=n, pickup=pk, fpv=[], pick=[])
    for key, lst in (('fpv', fpv), ('pick', pkf)):
        for fr in lst:
            k = lump(fr)
            if not k: continue
            (w, h), bb, opaque = size(k)
            bw, bh = (bb[2] - bb[0], bb[3] - bb[1]) if bb else (w, h)
            rec[key].append((k, w, h, bw, bh, k in texdef, opaque))
    if rec['fpv']: guns.append(rec)

def px(l, i): return sum((r[1] * r[2]) if i == 0 else (r[3] * r[4]) if i == 1 else r[6] for r in l)
guns.sort(key=lambda g: -px(g['fpv'], 0))
print('guns with first-person frames:', len(guns), ' doom-patch lumps:', len(PATCH))
print('fpv frames total', sum(len(g['fpv']) for g in guns), 'Mpx canvas', px(sum((g['fpv'] for g in guns), []), 0) / 1e6,
      'Mpx bbox', px(sum((g['fpv'] for g in guns), []), 1) / 1e6, 'Mpx opaque', px(sum((g['fpv'] for g in guns), []), 2) / 1e6)
print('pickup frames total', sum(len(g['pick']) for g in guns), 'Mpx canvas', px(sum((g['pick'] for g in guns), []), 0) / 1e6)
fl = sorted(len(g['fpv']) for g in guns); print('frames/gun median', fl[len(fl) // 2], 'p90', fl[int(len(fl) * .9)], 'max', fl[-1])
cv = sorted(px(g['fpv'], 0) for g in guns); print('canvas Mpx/gun median', cv[len(cv) // 2] / 1e6, 'p90', cv[int(len(cv) * .9)] / 1e6, 'max', cv[-1] / 1e6)
for g in guns[:10]:
    print(f"{g['gun']:34s} fpv {len(g['fpv']):3d} frames canvas {px(g['fpv'], 0) / 1e6:5.2f} Mpx bbox {px(g['fpv'], 1) / 1e6:5.2f} opaque {px(g['fpv'], 2) / 1e6:5.2f}; pickup {len(g['pick'])}; texdefs {sum(r[5] for r in g['fpv'])}")
for nm in ('RLBFG9000', 'RLMinigun', 'RLPistol', 'RLPlasmaRifle', 'RLLaserRifle', 'RLRocketLauncher'):
    g = next((x for x in guns if x['gun'] == nm), None)
    if g: print(f"{nm}: {len(g['fpv'])} frames, canvas {px(g['fpv'], 0)} px, bbox {px(g['fpv'], 1)}, opaque {px(g['fpv'], 2)}; pickup {g['pick'][:2]}")
big = max((r for g in guns for r in g['fpv']), key=lambda r: r[1] * r[2]); print('largest fpv frame', big)
json.dump(guns, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'survey.json'), 'w'))
