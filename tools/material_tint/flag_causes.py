"""Explains recolour_check.py's flagged frames: for each flagged gun and frame, measures what the original frame is made of
and names the likely cause. Usage: python flag_causes.py REFDIR FLAGGED_TXT > table.md
Pixel classes on opaque pixels (HSV of the original): dark (V < .12); grey metal (S < .18, V <= .85); flash (white-hot core S < .18 and V > .85,
or S > .45, V > .55, hue 0-70: muzzle fire); energy glow (S > .35, V > .35, hue 70-330: plasma, lasers, scope glass); skin/wood (hue 5-45,
S .18-.6: the hand and grips); other. A frame with little grey metal is a flash, glow or hand frame, which the method keeps
by design. A frame with much grey metal and almost nothing recoloured would be an unrecoloured gun body: marked BODY."""
import collections, colorsys, os, re, sys
import numpy as np

def classes(a):
    a = a[a[:, 3] > 0][:, :3] / 255.0
    n = len(a)
    if not n: return n, {}
    mx, mn = a.max(1), a.min(1); v = mx; s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)
    r, g, b = a[:, 0], a[:, 1], a[:, 2]; d = np.maximum(mx - mn, 1e-9)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    dark = v < .12
    white = ~dark & (s < .18) & (v > .85)  # white-hot flash core
    metal = ~dark & ~white & (s < .18)
    flash = white | (~dark & ~metal & (s > .45) & (v > .55) & (h < 70))
    glow = ~dark & ~metal & ~flash & (s > .35) & (v > .35) & (h >= 70) & (h < 330)
    skin = ~dark & ~metal & ~flash & ~glow & (h >= 5) & (h < 45) & (s >= .18) & (s < .6)
    other = ~(dark | metal | flash | glow | skin)
    return n, {k: float(m.mean()) for k, m in (('dark', dark), ('metal', metal), ('flash', flash), ('glow', glow), ('skin', skin), ('other', other))}

def cause(c, nano):
    if nano: return 'nano gun: few teal pixels change'
    if c['metal'] < .25:
        top = max(('flash', 'glow', 'skin', 'dark', 'other'), key=lambda k: c[k])
        return {'flash': 'muzzle flash / fire, little metal', 'glow': 'energy glow or lens, little metal', 'skin': 'hand or wooden grip, little metal',
                'dark': 'mostly black (shadow, lens or scope ring)', 'other': 'coloured parts, little grey metal'}[top]
    return 'BODY: grey metal kept'

def main(ref, flagged):
    rows = collections.defaultdict(list)
    for line in open(flagged):
        m = re.match(r'(\S+) (\S+) (\w+): ([\d.]+)% of (opaque|teal)', line)
        if m: rows[(m.group(1), m.group(2))].append((m.group(3), float(m.group(4)), m.group(5) == 'teal'))
    by_gun = collections.defaultdict(list)
    for (gun, frame), r in sorted(rows.items()):
        a = np.fromfile(os.path.join(ref, gun, frame + '.in.rgba'), np.uint8).reshape(-1, 4)
        n, c = classes(a)
        by_gun[gun].append((frame, len(r), min(x[1] for x in r), max(x[1] for x in r), n, c, cause(c, r[0][2])))
    print('| Gun | Frame | Materials flagged | % recoloured | Opaque px | Metal / flash / glow / skin / dark % | Cause |')
    print('|---|---|---|---|---|---|---|')
    tally = collections.Counter()
    for gun in sorted(by_gun):
        for f, k, lo, hi, n, c, why in by_gun[gun]:
            tally[why] += k
            pct = ' / '.join(f"{100 * c[x]:.0f}" for x in ('metal', 'flash', 'glow', 'skin', 'dark')) if c else '-'
            print(f'| {gun} | {f} | {k} | {lo:.1f}-{hi:.1f} | {n} | {pct} | {why} |')
    print()
    for why, k in tally.most_common(): print(f'- {why}: {k} flagged gun-material frames')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
