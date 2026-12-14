"""DRLA sprite access for the flash-layer tools: sprite index, DECORATE frame sequences, firing/pre-shot pairs, PNG loading,
and review-sheet drawing. Reads the local extracted mods (GameMods/ExtractedData, not committed)."""
import io, os, re, struct
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.normpath(os.path.join(_HERE, '..', '..', 'GameMods', 'ExtractedData'))
if not os.path.isdir(_DATA): _DATA = r'D:\dev\DoomDaggerfall\GameMods\ExtractedData'   # worktrees have no GameMods
ROOTS = [os.path.join(_DATA, 'DoomRL_Arsenal_1.1.5'), os.path.join(_DATA, 'DRLAX_1.2b')]

png, actors = {}, {}      # sprite lump -> path; actor name -> (parent, DECORATE body)
for _root in ROOTS:
    for dp, _, fs in os.walk(_root):
        for f in fs:
            stem, ext = os.path.splitext(f)                          # some sprites have no file ending (RLJudgeOfTheDead)
            if ext.lower() in ('.png', '') and 'sprites' in dp.lower(): png.setdefault(stem.upper(), os.path.join(dp, f))
    for dp, _, fs in os.walk(os.path.join(_root, 'actors')):
        for f in fs:
            t = open(os.path.join(dp, f), errors='ignore').read()
            for m in re.finditer(r'^\s*ACTOR\s+(\w+)\s*(?::\s*(\w+))?[^{\n]*\s*\{(.*?)^\}', t, re.S | re.I | re.M):
                actors.setdefault(m[1], (m[2], m[3]))


def is_a(n, base):
    while n:
        if n.lower() == base.lower(): return True
        n = actors.get(n, (None,))[0]
    return False


def prop(n, pattern):
    """First match of a one-group pattern in the actor's DECORATE, else in its parents'."""
    while n in actors:
        m = re.search(pattern, actors[n][1], re.I | re.M)
        if m: return m[1]
        n = actors[n][0]


def parallel(fn, jobs):
    """fn over jobs on most of the cores, results in order. Each worker uses one maths thread, or they slow each other down."""
    os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
    with ProcessPoolExecutor(max((os.cpu_count() or 1) - 4, 1)) as pool: yield from pool.map(fn, jobs)


def guns():
    """Every DRLA/DRLAX first-person weapon with a Ready state."""
    return sorted(n for n, (_, body) in actors.items()
                  if is_a(n, 'Weapon') and not n.endswith('Pickup') and 'Fist' not in n
                  and re.search(r'\bReady\s*:', body, re.I))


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


W0, H0, OX, OY = 640, 480, 200, 120
def on_canvas(a, grab):
    """Sprite placed on a fixed canvas by its grAb offset, so frames of one gun line up as the game draws them."""
    c = np.zeros((H0, W0, 4), np.uint8); y, x = OY - grab[1], OX - grab[0]
    ys, xs, ye, xe = max(y, 0), max(x, 0), min(y + a.shape[0], H0), min(x + a.shape[1], W0)
    if ye > ys and xe > xs: c[ys:ye, xs:xe] = a[ys - y:ye - y, xs - x:xe - x]
    return c


def frame(name):
    return on_canvas(*load(name))


STATE = re.compile(r'^\s*"?([A-Z0-9_#\-]{4})"?\s+"?([A-Z\[\]\\^#]+)"?\s+-?\d+(.*)$', re.I)
UNMARKED_SHOTS = {'STELC0'}      # firing frames DRLA doesn't mark Bright: the Stealth Rifle's second flash frame
# Sprites DRLA marks Bright that are not shots: the Widowmaker's little screen (its Flash state shows the alt-fire mode,
# lit because it glows). Not firing frames and not normal frames either: they keep no part in the flash work and are
# coloured as plain frames (owner, 2026-12-14: "treat its little screen as a screen"). dd_flash.cpp IsNotShot matches it.
NOT_SHOTS = {'WSMX', 'WSMS', 'WSMF', 'WSMN', 'WSMQ'}
def frame_sequence(body):
    """First-person frames in file order: (lump, is_bright). UNMARKED_SHOTS count as bright; NOT_SHOTS are left out."""
    st = re.search(r'States\s*\{(.*)', body, re.S | re.I); out = []
    for line in (st.group(1).splitlines() if st else []):
        m = STATE.match(line)
        if not m or m[1].upper() in ('TNT1', '####', '----') or m[1].upper() in NOT_SHOTS: continue
        bright = bool(re.search(r'\bbright\b', m[3], re.I))
        for c in m[2].upper():
            k = next((m[1].upper() + c + s for s in '018' if m[1].upper() + c + s in png), None)
            if k: out.append((k, bright or k in UNMARKED_SHOTS))
    return out


def firing_pairs(seq):
    """(firing frame, pre-shot frame) pairs and the normal (non-firing) frames. Firing = 'Bright' frames. The pre-shot frame is
    the nearest non-firing frame of the same sprite set (earlier first), else the nearest earlier non-firing frame.
    decompose.pick_pre then replaces it with the best-matching normal frame when one matches."""
    normal = [k for k in dict.fromkeys(k for k, _ in seq) if k not in {k for k, b in seq if b}]
    pairs = []
    for i, (k, bright) in enumerate(seq):
        if not bright: continue
        same = [j for j in range(i - 1, -1, -1) if not seq[j][1] and seq[j][0][:4] == k[:4]] or \
               [j for j in range(i + 1, len(seq)) if not seq[j][1] and seq[j][0][:4] == k[:4]]
        pre = seq[same[0]][0] if same else next((seq[j][0] for j in range(i - 1, -1, -1) if not seq[j][1]), normal[0] if normal else None)
        if pre and (k, pre) not in pairs: pairs.append((k, pre))
    pairs = [p for p in pairs if not p[0].startswith('ZOOM')]   # scope overlays, not shots
    return pairs, normal


def colour_key(rgb):
    rgb = rgb.astype(int); return ((rgb[..., 0] >> 3) << 10) | ((rgb[..., 1] >> 3) << 5) | (rgb[..., 2] >> 3)


def gun_colour_table(frames):
    """Colours (5 bits per channel, +-1 step on one channel) present in the gun's normal frames. table[colour_key(rgb)] -> bool."""
    t = np.zeros(1 << 15, bool)
    for k in frames:
        a = load(k)
        if a is None: continue
        kk = colour_key(a[0][..., :3])[a[0][..., 3] > 0]
        for d in (0, 1, -1, 32, -32, 1024, -1024): t[np.clip(kk + d, 0, (1 << 15) - 1)] = True
    return t


# ---------------------------------------------------------------- review sheets
def crop_all(imgs):
    m = np.zeros(imgs[0].shape[:2], bool)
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
