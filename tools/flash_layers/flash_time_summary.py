"""Summarises -ddflashtime's DDTIME lines (dd_flash_time.cpp) from one or more run.out files.
usage: python flash_time_summary.py RUN.OUT [RUN.OUT ...] [--top N]
For each gun, case (cold / disk / equip / reload / memory) and look: the median and the largest wall time over the ammos, with the
median of each stage. With a sweep (-ddflashtime all), also the N slowest guns by cold wall time."""
import re, statistics, sys
from collections import defaultdict

FIELDS = ['wall', 'read', 'worker', 'tint', 'layers', 'draw']

def main():
    args = sys.argv[1:]
    top = int(args[args.index('--top') + 1]) if '--top' in args else 10
    files = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] != '--top')]
    rows = defaultdict(list)
    for f in files:
        for line in open(f, errors='replace'):
            m = re.match(r'DDTIME (\S+) (cold|disk|equip|reload|memory) (\S+) (\S+) frames=(\d+) (.*)', line)
            if not m:
                continue
            vals = dict(kv.split('=') for kv in m.group(6).split())
            if 'pick' in vals:  # an older log: fold its stages into today's
                vals['layers'] = float(vals['pick']) + float(vals['split'])
                vals['draw'] = float(vals['ammo']) + float(vals['compose'])
            rows[(m.group(1), m.group(2), m.group(3))].append({k: float(vals[k]) for k in FIELDS} | {'ammo_name': m.group(4), 'frames': int(m.group(5))})
    print('gun case look (n ammos, frames): median wall / max wall (ammo) | medians: ' + ' '.join(FIELDS[1:]))
    for (gun, case, look), rs in sorted(rows.items()):
        worst = max(rs, key=lambda r: r['wall'])
        med = {k: statistics.median(r[k] for r in rs) for k in FIELDS}
        print(f"{gun} {case} {look} ({len(rs)}, {rs[0]['frames']}): {med['wall']:.0f} / {worst['wall']:.0f} ({worst['ammo_name']}) | "
              + ' '.join(f"{k}={med[k]:.0f}" for k in FIELDS[1:]))
    cold = sorted(((max(r['wall'] for r in rs), gun, look) for (gun, case, look), rs in rows.items() if case == 'cold'), reverse=True)
    if len(cold) > 2:
        print(f'\nslowest {top} cold:')
        for wall, gun, look in cold[:top]:
            print(f'  {gun} {look}: {wall:.0f} ms')


if __name__ == '__main__':
    main()
