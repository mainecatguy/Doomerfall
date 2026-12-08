"""Review sheets for every DRLA/DRLAX gun with the firing-frame method in method.py.
usage: python run.py OUTDIR MATERIAL [--only NAME,...]
Per firing frame: pre-shot (original), firing (original), pre-shot tinted, firing tinted, masks (debug).
Masks: green = gun (tinted), red = flame (kept), magenta = flame on the gun (kept), yellow = split into metal + flash, white line = aligned pre-shot outline.
Guns with "nano" in the name use only the nano converter (teal -> energy colour), on every frame; no masks.
Guns in method.GLOW_MAP_GUNS use the glow map on firing frames; guns in method.GLINT_GUNS tint small white specks and give highlights the material hue."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drla, method, nano

NOT_NANO = {'RLNanoShrapnelPlasmaShotgun'}   # owner 2026-12-07: "nano" in the name, but converted as a regular gun (full tint)

def firing_pairs(seq):
    """(firing frame, pre-shot frame): the pre-shot frame is the nearest non-firing frame of the same sprite set (earlier first),
    else the nearest earlier non-firing frame (else the first one)."""
    normal = [k for k in dict.fromkeys(k for k, _ in seq) if k not in {k for k, b in seq if b}]
    pairs = []
    for i, (k, bright) in enumerate(seq):
        if not bright: continue
        # prefer a non-firing frame of the same sprite set (AFJ2B0 -> AFJ2A0, not the single pistol's AFJKA0): earlier, then later
        same = [j for j in range(i - 1, -1, -1) if not seq[j][1] and seq[j][0][:4] == k[:4]] or                [j for j in range(i + 1, len(seq)) if not seq[j][1] and seq[j][0][:4] == k[:4]]
        pre = seq[same[0]][0] if same else next((seq[j][0] for j in range(i - 1, -1, -1) if not seq[j][1]), normal[0] if normal else None)
        if pre and (k, pre) not in pairs: pairs.append((k, pre))
    return pairs, normal

def main():
    out, mat = sys.argv[1], sys.argv[2]
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    os.makedirs(out, exist_ok=True)
    guns = sorted(n for n, (_, body) in drla.actors.items()
                  if drla.is_a(n, 'Weapon') and not n.endswith('Pickup') and 'Fist' not in n and re.search(r'\bReady\s*:', body, re.I))
    index, done = [], {}
    for n in guns:
        if only and n not in only: continue
        seq = drla.frame_sequence(drla.actors[n][1])
        if not seq: index.append(f'{n}: no loadable first-person frames'); continue
        pairs, normal = firing_pairs(seq)
        sig = tuple(sorted(set(k for k, _ in pairs))) or tuple(sorted(set(normal))[:4])
        if sig in done: index.append(f'{n}: same frames as {done[sig]}'); continue
        done[sig] = n; rows = []; is_nano = 'nano' in n.lower() and n not in NOT_NANO
        method.SPECK_KEEP = method.TINTED_GLINTS = n in method.GLINT_GUNS
        nano_tint = is_nano and n in method.GLINT_GUNS       # nano gun on the glint list: normal tint + glint fix, then the teal swap
        if nano_tint: is_nano = False
        normal_fn = (lambda c: nano.convert(c, mat)) if is_nano else (lambda c: nano.convert(method.tint_normal(c, mat), mat)) if nano_tint else (lambda c: method.tint_normal(c, mat))
        try:
            if not pairs:
                ims, lbs = [], []
                for k in normal[:4]:
                    c = drla.on_canvas(*drla.load(k)); ims += [c, normal_fn(c)]; lbs += [k, k + ' tinted']
                rows.append(drla.row(drla.crop_all(ims), lbs)); note = 'no Bright firing frames'
            else:
                gc = drla.gun_colour_table(normal); note = f'{len(pairs)} firing frame(s)'
                for k, pre in pairs[:12]:
                    F, P = drla.on_canvas(*drla.load(k)), drla.on_canvas(*drla.load(pre)); dbg = {}
                    if is_nano: T, mv = nano.convert(F, mat), F
                    else:
                        T = method.tint_firing_for(n, F, P, mat, gc, dbg); mv = method.mask_view(F, dbg)
                        if nano_tint: T = nano.convert(T, mat)
                    rows.append(drla.row(drla.crop_all([P, F, normal_fn(P), T, mv]),
                                         [f'pre {pre}', f'fire {k}', 'pre tinted', 'tinted', 'masks']))
                if len(pairs) > 12: note += f' (first 12 shown of {len(pairs)})'
            drla.sheet(rows, f'{n} - {mat} - {note}' + (' - nano converter' if is_nano else ' - glow map' if n in method.GLOW_MAP_GUNS else '') + (' - speck fix + tinted glints' if n in method.GLINT_GUNS else '')).save(os.path.join(out, n + '.png'))
            index.append(f'{n}: {note}'); print(n, note, flush=True)
        except Exception as e:
            index.append(f'{n}: ERROR {e!r}'); print(n, 'ERROR', e, flush=True)
    open(os.path.join(out, 'index.txt'), 'w', encoding='utf-8').write('\n'.join(index) + '\n')

if __name__ == '__main__':
    main()
