"""DRLA data (sprite index, DECORATE frame sequences, PNG loading) and review-sheet drawing. No tinting here."""
import io, os, re, site, struct, sys
if site.getusersitepackages() not in sys.path: sys.path.append(site.getusersitepackages())
import numpy as np
from PIL import Image, ImageDraw

ROOTS = [r'D:\dev\DoomDaggerfall\GameMods\ExtractedData\DoomRL_Arsenal_1.1.5', r'D:\dev\DoomDaggerfall\GameMods\ExtractedData\DRLAX_1.2b']

# =============================================================== DRLA data
def colour_key(rgb): rgb = rgb.astype(int); return ((rgb[..., 0] >> 3) << 10) | ((rgb[..., 1] >> 3) << 5) | (rgb[..., 2] >> 3)
def gun_colour_table(frames):
    """Colours (5 bits per channel, +-1 step on one channel) present in the gun's normal frames."""
    t = np.zeros(1 << 15, bool)
    for k in frames:
        a = load(k)
        if a is None: continue
        kk = colour_key(a[0][..., :3])[a[0][..., 3] > 0]
        for d in (0, 1, -1, 32, -32, 1024, -1024): t[np.clip(kk + d, 0, (1 << 15) - 1)] = True
    return t

png, actors = {}, {}
for root in ROOTS:
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.lower().endswith('.png') and 'sprites' in dp.lower(): png.setdefault(f[:-4].upper(), os.path.join(dp, f))
    for dp, _, fs in os.walk(os.path.join(root, 'actors')):
        for f in fs:
            t = open(os.path.join(dp, f), errors='ignore').read()
            for m in re.finditer(r'^\s*ACTOR\s+(\w+)\s*(?::\s*(\w+))?[^{\n]*\s*\{(.*?)^\}', t, re.S | re.I | re.M): actors.setdefault(m[1], (m[2], m[3]))

def is_a(n, base):
    for _ in range(20):
        if not n: return False
        if n.lower() == base.lower(): return True
        n = actors.get(n, (None,))[0]
    return False

def load(name):
    """RGBA array and grAb offset; keeps only standard PNG chunks (some DRLA PNGs fail in Pillow otherwise)."""
    b = open(png[name], 'rb').read()
    if b[1:4] != b'PNG': return None
    o, i, grab = b[:8], 8, (0, 0)
    while i < len(b):
        n = struct.unpack('>I', b[i:i + 4])[0]; t = b[i + 4:i + 8]
        if t == b'grAb': grab = struct.unpack('>ii', b[i + 8:i + 16])
        if t in (b'IHDR', b'PLTE', b'tRNS', b'IDAT', b'IEND'): o += b[i:i + 12 + n]
        i += 12 + n
    return np.array(Image.open(io.BytesIO(o)).convert('RGBA')), grab

STATE = re.compile(r'^\s*"?([A-Z0-9_#\-]{4})"?\s+"?([A-Z\[\]\\^#]+)"?\s+-?\d+(.*)$', re.I)
def frame_sequence(body):
    """First-person frames in file order: (lump, is_bright)."""
    st = re.search(r'States\s*\{(.*)', body, re.S | re.I); out = []
    for line in (st.group(1).splitlines() if st else []):
        m = STATE.match(line)
        if not m or m[1].upper() in ('TNT1', '####', '----'): continue
        bright = bool(re.search(r'\bbright\b', m[3], re.I))
        for c in m[2].upper():
            k = next((m[1].upper() + c + s for s in '018' if m[1].upper() + c + s in png), None)
            if k: out.append((k, bright))
    return out

# =============================================================== sheets
W0, H0, OX, OY = 640, 480, 200, 120
def on_canvas(a, grab):
    c = np.zeros((H0, W0, 4), np.uint8); y, x = OY - grab[1], OX - grab[0]
    ys, xs, ye, xe = max(y, 0), max(x, 0), min(y + a.shape[0], H0), min(x + a.shape[1], W0)
    if ye > ys and xe > xs: c[ys:ye, xs:xe] = a[ys - y:ye - y, xs - x:xe - x]
    return c
def crop_all(imgs):
    m = np.zeros((H0, W0), bool)
    for i in imgs: m |= i[..., 3] > 0
    ys, xs = np.nonzero(m); return [i[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for i in imgs]
def row(imgs, labels, z=2):
    ims = [Image.fromarray(i, 'RGBA').resize((i.shape[1] * z, i.shape[0] * z), Image.NEAREST) for i in imgs]
    t = Image.new('RGBA', (sum(i.width for i in ims) + 8 * (len(ims) + 1), max(i.height for i in ims) + 22), (60, 60, 60, 255))
    d = ImageDraw.Draw(t); x = 8
    for i, lb in zip(ims, labels): t.paste(i, (x, 18), i); d.text((x, 3), lb, fill=(230, 230, 230, 255)); x += i.width + 8
    return t
def sheet(rows, title):
    s = Image.new('RGBA', (max(p.width for p in rows) + 16, sum(p.height for p in rows) + 30 + 6 * len(rows)), (40, 40, 40, 255))
    d = ImageDraw.Draw(s); d.text((8, 8), title, fill=(255, 255, 160, 255)); y = 28
    for p in rows: s.paste(p, (8, y)); y += p.height + 6
    return s

