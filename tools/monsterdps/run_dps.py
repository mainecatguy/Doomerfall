"""Measures monster damage per second in UZDoom and prices monsters with the section 8.3 square law.

usage: python tools/monsterdps/run_dps.py <uzdoom.exe> <workdir> [--set calib|targets|all|melee|NAMES] [--stand] [--fit NAMES] [--runs 4]
                                         [--timescale 100] [--maxsecs 120] [--timeout 1800] [--seed N] [--floor 0.10]
                                         [--prices mods/doomerfall/src/doomerfall_encounters.txt [--write]]

Builds monsterdps.pk3 (an 8192-unit square UDMF arena, a test player and a run handler from pk3/), then launches,
through scripts/overnight/quiet_run.py (a private desktop the owner never sees), DOOM2.WAD with Colourful Hell + DRLA Arsenal, Monsters, DRLAX + ch-compat (the project load order) and the test pk3.
Each monster is spawned 300 units (10 m) from the player, who faces it and strafes left and right with erratic
lengths of at most 1 s each way. A run ends when the player has taken 500 damage or after --maxsecs game seconds.
`+i_timescale` runs game time faster than real time; it is a stock UZDoom cvar, so no engine change.
A monster's projectile damage (direct and splash) is floored at --floor (owner: 10%) of the sheet damage (listed
direct-hit damage) of every projectile it fired, so
plain projectiles a strafer dodges still count. --set all adds a stand-still pass for melee-only monsters.
Writes workdir/<pass>/<pass>.log (whole console), dps.csv (one row per run), shots.txt (projectiles per monster),
workdir/points.csv, and prints a points table. --prices checks the encounter file's `fixed` lines against this run
(exit 1 on a difference); with --write it sets them instead. WhitePE2 and WhiteVile keep their placeholders.
"""
import argparse
import csv
import io
import math
import os
import re
import statistics
import subprocess
import sys
import threading
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']
CH = 'ColourfulHell_1_04.pk3'
BAD = re.compile(r'monsterdps\.pk3:\S+, line \d+|Script error, "monsterdps|\bFatal error|VM execution aborted|Execution could not continue', re.I)

# The 17 stock monsters with health and the approved section 8.3 points (calibration: Former Human = 1).
STOCK = [('Zombieman', 20, 1.0), ('DoomImp', 60, 1.3), ('LostSoul', 100, 1.8), ('ShotgunGuy', 30, 1.9),
         ('Demon', 150, 2.9), ('Spectre', 150, 3.2), ('ChaingunGuy', 70, 4.5), ('Cacodemon', 400, 4.8),
         ('PainElemental', 400, 4.8), ('HellKnight', 500, 6.2), ('Fatso', 600, 8.4), ('BaronOfHell', 1000, 8.8),
         ('Revenant', 300, 9.0), ('Arachnotron', 500, 10.6), ('Archvile', 700, 20.0), ('Cyberdemon', 4000, 43.0),
         ('SpiderMastermind', 3000, 46.0)]

# Non-EX Black and White monsters and DRLA bosses, with health and today's placeholder points (ENCPOOL dump,
# chdrla, 2026-12-01, before BlackImp1 was raised to 60).
TARGETS = [
    ('BlackImp1', 3800, 20.69), ('WhiteImp2', 6666, 27.41), ('BlackZombie1', 2500, 22.36), ('WhiteZombie1', 2800, 23.66),
    ('BlackSG3', 1950, 30.64), ('WhiteSG2', 5000, 49.06), ('BlackCguy2', 4500, 72.16), ('WhiteCguy2', 7777, 94.86),
    ('BlackDemon3', 4500, 31.77), ('WhiteDemon2', 8000, 42.36), ('BlackSpectre2', 3000, 28.62),
    ('Whitespectre2', 7500, 45.25), ('BlackLSoul3', 1500, 13.94), ('WhiteLSoul2', 4500, 24.15),
    ('BlackCaco2', 5000, 33.94), ('WhiteCaco2', 5000, 33.94), ('BlackPE2', 5000, 33.94), ('WhitePE2', 5000, 33.94),
    ('BlackHK2', 5555, 41.33), ('WhiteHK3', 5000, 39.21), ('BlackBaron2', 8907, 52.53), ('WhiteBaron2', 13069, 63.63),
    ('BlackRevenant3', 4500, 69.71), ('Whiterevenant2', 8866, 97.85), ('BlackSP2', 5342, 69.30),
    ('WhiteSP11', 7000, 79.32), ('BlackFatso2', 9001, 65.07), ('WhiteFatso2', 15000, 84.00), ('BlackVile', 7750, 133.10),
    ('WhiteVile', 13000, 172.38), ('BlackCybie2', 14500, 163.74), ('WhiteCybie2', 21000, 197.05),
    ('Blackmind2', 11111, 177.05), ('Whitemind2', 15000, 205.72),
    ('RLBruiserBrother', 2500, 13.91), ('RLAgonyElemental', 5000, 16.97), ('RLSuperTechvile', 2400, 37.03),
    ('RLFinalTechvile', 15000, 92.58), ('RLTerminator', 7000, 56.88), ('RLAbominant', 12000, 37.57)]


def arena_wad(half=4096, ceil=1024):
    s = half
    verts = [(-s, s), (s, s), (s, -s), (-s, -s)]  # clockwise, so each line's right (front) side faces inward
    t = ['namespace = "zdoom";']
    for x, y in verts:
        t.append(f'vertex {{ x = {x}.0; y = {y}.0; }}')
    for i in range(4):
        t.append(f'linedef {{ v1 = {i}; v2 = {(i + 1) % 4}; sidefront = {i}; blocking = true; }}')
    for i in range(4):
        t.append('sidedef { sector = 0; texturemiddle = "BROWN1"; }')
    t.append(f'sector {{ heightfloor = 0; heightceiling = {ceil}; texturefloor = "FLAT1"; textureceiling = "FLAT1"; '
             'lightlevel = 255; }')
    t.append('thing { x = 0.0; y = 0.0; type = 1; angle = 0; skill1 = true; skill2 = true; skill3 = true; '
             'skill4 = true; skill5 = true; single = true; }')
    textmap = '\n'.join(t).encode('ascii')
    lumps = [(b'DPSARENA', b''), (b'TEXTMAP', textmap), (b'ENDMAP', b'')]
    data, dirs, ofs = b'', b'', 12
    for name, body in lumps:
        dirs += ofs.to_bytes(4, 'little') + len(body).to_bytes(4, 'little') + name.ljust(8, b'\0')
        data += body
        ofs += len(body)
    return b'PWAD' + len(lumps).to_bytes(4, 'little') + (12 + len(data)).to_bytes(4, 'little') + data + dirs


def build_pk3(path):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in os.listdir(os.path.join(HERE, 'pk3')):
            z.write(os.path.join(HERE, 'pk3', fn), fn)
        z.writestr('maps/DPSARENA.wad', arena_wad())


def run(exe, work, files, names, a, stand, tag):
    # Through quiet_run (AGENTS.md): a private desktop the owner never sees. quiet_run's stdout is UZDoom's, since
    # the game inherits its handles, and killing quiet_run ends its job object, which holds exactly this game.
    cmd = [sys.executable, a.quietrun, '--timeout', str(int(a.timeout) + 30), '--cwd', work, '--', exe, '-iwad', os.path.join(a.wads, 'DOOM2.WAD'), '-file', *files, '-config', os.path.join(work, 'dps.ini'),
           '-nosound', '-stdout', '-noactivate', '-skill', '3', '-rngseed', str(a.seed), '-width', '320', '-height', '240',
           '+vid_fullscreen', '0', '+i_pauseinbackground', '0', '+vid_activeinbackground', '1',
           '+vid_lowerinbackground', '0', '+vid_maxfps', '0', '+vid_vsync', '0', '+cl_capfps', '0',
           '+set', 'dpstest_list', ','.join(names), '+set', 'dpstest_runs', str(a.runs),
           '+set', 'dpstest_maxtics', str(int(a.maxsecs * 35)), '+set', 'dpstest_timescale', str(a.timescale), '+set', 'dpstest_stand', '1' if stand else '0', '+map', 'DPSARENA']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=work, text=True,
                            encoding='utf-8', errors='replace')
    lines, stamps = [], {}

    def reader():
        for l in proc.stdout:
            l = l.rstrip()
            if l.startswith('DPSTEST begin') or l.startswith('DPSTEST done'):
                stamps[l.split()[1]] = time.monotonic()
            lines.append(l)
    th = threading.Thread(target=reader, daemon=True)
    th.start()
    start = time.monotonic()
    last = 0
    while time.monotonic() - start < a.timeout and proc.poll() is None:
        if any('DPSTEST done' in l or BAD.search(l) for l in lines):
            time.sleep(0.3)
            break
        n = sum(1 for l in lines if l.startswith('DPSTEST monster'))
        if n != last:
            print(f'  {n}/{len(names)} monsters, {time.monotonic() - start:.0f} s', flush=True)
            last = n
        time.sleep(0.5)
    wall = time.monotonic() - start
    if proc.poll() is None:
        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
    try:
        proc.wait(15)
    except subprocess.TimeoutExpired:
        pass
    th.join(2)
    test = stamps['done'] - stamps['begin'] if 'done' in stamps and 'begin' in stamps else None
    lines.append(f'(run took {wall:.1f} s wall, measuring {test} s wall, exit {proc.poll()})')
    print(f'measuring took {test} s of wall time')
    with open(os.path.join(work, tag + '.log'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    return lines, wall


# Owner (2026-12-01): "Monster prices keep but floor projectile damage at 10% of its sheet damage". A strafing test
# player dodges nearly every plain projectile, so a monster's measured projectile damage counts as at least this
# share of the sheet damage of all the projectiles it fired, pooled over its runs (see SheetDamage in pk3/zscript.zs).
FLOOR = 0.10
# Summoners and revivers keep their placeholders: an empty arena has no corpses or allies (monsterdps 01).
KEEP = {'WhitePE2': 'summons', 'WhiteVile': 'revives'}
# Melee-only monsters land nothing on a strafer, so they are priced from a stand-still pass, scaled on stock melee.
STAND_FIT = ['Demon', 'Spectre', 'LostSoul']
STAND_TARGETS = ['Whitespectre2']
# The stand-still pass runs the whole melee list, in this order, as monsterdps 01 did: the seeded game's rolls
# depend on what ran before, so the same list keeps the same measurement.
MELEE = ['Demon', 'Spectre', 'LostSoul', 'BlackDemon3', 'WhiteDemon2', 'BlackSpectre2', 'Whitespectre2', 'BlackLSoul3',
         'WhiteLSoul2']
PRICE = re.compile(r'^(own\s+(\S+)\s+\S+\s+fixed\s+)([0-9.]+)', re.M)


def parse(lines):
    """Result rows, with psheet completed by the damage-function shots (fshots, counted per class during the run)
    at the class means the test found after all runs (`DPSTEST sheet`)."""
    means = {}
    for l in lines:
        m = re.match(r'DPSTEST sheet proj=(\S+) mean=(\S+)', l)
        if m:
            means[m.group(1)] = float(m.group(2))
    rows = []
    for l in lines:
        m = re.match(r'DPSTEST result (.*)', l)
        if m:
            d = dict(kv.split('=', 1) for kv in m.group(1).split(' '))
            fsheet = 0.0
            for part in d.pop('fshots').split(','):
                if part != '-':
                    cls, n = part.rsplit(':', 1)
                    if cls not in means:
                        raise SystemExit(f'no DPSTEST sheet line for damage-function projectile {cls}')
                    fsheet += int(n) * means[cls]
            d['psheet'] = f'{float(d["psheet"]) + fsheet:.1f}'
            rows.append(d)
    return rows


def pool(rows, floor):
    """Per monster, pooled over its runs: raw DPS, and DPS with its projectile damage (direct and splash) counted as
    at least floor x the sheet damage of every projectile it fired."""
    out = {}
    for r in rows:
        d = out.setdefault(r['cls'], {'dmg': 0, 'pdmg': 0, 'psheet': 0.0, 'tics': 0, 'runs': []})
        d['dmg'] += int(r['dmg'])
        d['pdmg'] += int(r['pdmg'])
        d['psheet'] += float(r['psheet'])
        d['tics'] += int(r['tics'])
        d['runs'].append(float(r['dps']))
    for d in out.values():
        secs = d['tics'] / 35
        d['raw'] = d['dmg'] / secs if secs else 0
        d['pfloored'] = max(d['pdmg'], floor * d['psheet'])
        d['dps'] = (d['dmg'] - d['pdmg'] + d['pfloored']) / secs if secs else 0
    return out


def fit_scale(stats, names, info):
    """Geometric mean of approved points / sqrt(health x DPS) over the named stock monsters that landed damage."""
    ratios = [math.log(info[n][1] / math.sqrt(info[n][0] * stats[n]['dps'])) for n in names
              if n in stats and stats[n]['dps'] > 0]
    return (math.exp(statistics.mean(ratios)) if ratios else None), len(ratios)


def measure(a, files, names, stand, tag):
    work = os.path.join(a.work, tag)
    os.makedirs(work, exist_ok=True)
    lines, wall = run(a.exe, work, files, names, a, stand, tag)
    bad = [l for l in lines if BAD.search(l)]
    for l in bad[:10]:
        print('ERROR', l)
    for l in lines:
        if l.startswith('DPSTEST missing') or l.startswith('DPSTEST nospawn'):
            print(l)
    rows = parse(lines)
    with open(os.path.join(work, 'dps.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['cls', 'run', 'dmg', 'hits', 'tics', 'dps', 'capped', 'dist', 'monhp', 'pdmg',
                                          'psheet'])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(work, 'shots.txt'), 'w', encoding='utf-8') as f:
        # Per-class sheet is 0 for damage-function classes; their means are the `DPSTEST sheet` lines at the end.
        f.write('\n'.join(l for l in lines if l.startswith('DPSTEST shots') or l.startswith('DPSTEST sheet')))
    done = any(l.startswith('DPSTEST done') for l in lines)
    measured = len(set(r['cls'] for r in rows))
    print(f'{tag}: wall {wall:.1f} s, timescale {a.timescale}, {measured}/{len(names)} monsters measured, done {done}')
    return rows, done and not bad


def check_prices(path, prices, write):
    """Compares (or with write, sets) each `own <cls> <group> fixed <points>` line against the measured prices."""
    with open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    seen, wrong = set(), []

    def sub(m):
        n = m.group(2)
        if n not in prices:
            return m.group(0)
        seen.add(n)
        new = f'{prices[n]:.1f}'
        if float(m.group(3)) != float(new):
            wrong.append((n, m.group(3), new))
        return m.group(1) + new
    text = PRICE.sub(sub, text)
    for n, old, new in wrong:
        print(f'{"SET" if write else "MISMATCH"} {n}: file {old}, measured {new}')
    missing = sorted(set(prices) - seen)
    for n in missing:
        print(f'NO LINE {n}: measured {prices[n]:.1f} but the file has no fixed line for it')
    if write and wrong:
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    ok = not missing and (write or not wrong)
    verb = 'set' if write else 'differ'
    print(f'prices: {len(seen)} fixed lines checked, {len(wrong)} {verb}, {len(missing)} missing: '
          f'{"PASS" if ok else "FAIL"}')
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('work')
    ap.add_argument('--set', default='all', help='all (strafing pass plus the stand-still pass for melee-only '
                    'monsters), calib, targets, melee, or a comma list')
    ap.add_argument('--runs', type=int, default=4)
    ap.add_argument('--timescale', type=float, default=100)
    ap.add_argument('--maxsecs', type=float, default=120)
    ap.add_argument('--timeout', type=float, default=1800)
    ap.add_argument('--stand', action='store_true', help='the player stands still instead of strafing (not with all)')
    ap.add_argument('--fit', default='', help='stock monsters to fit the scale on (default: all but Archvile)')
    ap.add_argument('--floor', type=float, default=FLOOR, help='projectile damage floor as a share of sheet damage')
    ap.add_argument('--prices', default='', help='encounter file whose fixed prices are checked against this run')
    ap.add_argument('--write', action='store_true', help='with --prices, write the measured prices into the file')
    ap.add_argument('--seed', type=int, default=20261201, help='fixed -rngseed, so a run repeats exactly')
    ap.add_argument('--wads', default=r'D:\dev\DoomDaggerfall\GameResources\wads')
    ap.add_argument('--mods', default=r'D:\dev\DoomDaggerfall\GameMods')
    ap.add_argument('--chcompat', default=r'D:\dev\DoomDaggerfall-build\ch-compat.pk3')
    ap.add_argument('--quietrun', default=os.path.normpath(os.path.join(HERE, '..', '..', 'scripts', 'overnight',
                                                                         'quiet_run.py')))
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    info = {n: (h, p) for n, h, p in STOCK + TARGETS}
    stock = {n for n, _, _ in STOCK}
    stand_pass = []
    if a.set == 'melee':
        names = MELEE
    elif a.set == 'calib':
        names = [n for n, _, _ in STOCK]
    elif a.set == 'targets':
        names = [n for n, _, _ in TARGETS]
    elif a.set == 'all':
        names = [n for n, _, _ in STOCK + TARGETS]
        stand_pass = MELEE
    else:
        names = a.set.split(',')
    pk3 = os.path.join(a.work, 'monsterdps.pk3')
    build_pk3(pk3)
    files = [os.path.join(a.mods, CH)] + [os.path.join(a.mods, n) for n in DRLA] + [a.chcompat, pk3]
    stand_only = a.stand and not stand_pass
    rows, ok = measure(a, files, names, stand_only, 'stand' if stand_only else 'strafe')
    stats = pool(rows, a.floor)
    fh = stats.get('Zombieman', {}).get('dps')
    k_fh = 1 / math.sqrt(20 * fh) if fh else None
    fit = a.fit.split(',') if a.fit else [n for n, _, _ in STOCK if n != 'Archvile']
    k, nfit = fit_scale(stats, fit, info)
    print(f'floor {a.floor:.0%} of projectile sheet damage; Former Human DPS {fh}, scale (FH = 1) {k_fh}, '
          f'scale (fitted on {nfit} stock) {k}')
    stand_stats, k_stand = {}, None
    if stand_pass:
        srows, sok = measure(a, files, stand_pass, True, 'stand')
        ok = ok and sok
        stand_stats = pool(srows, a.floor)
        k_stand, nsfit = fit_scale(stand_stats, STAND_FIT, info)
        print(f'stand-still scale (fitted on {nsfit} stock melee) {k_stand}')

    # One row per strafing result, then the stand-still rows. Melee-only targets are priced from their stand row.
    table = [(n, 'strafe', stats, k) for n in names if n in stats]
    table += [(n, 'stand', stand_stats, k_stand) for n in stand_pass if n in stand_stats]
    prices = {}
    with open(os.path.join(a.work, 'points.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['cls', 'health', 'pass', 'runs_dps', 'raw_dps', 'proj_dmg', 'proj_floored', 'proj_sheet',
                    'floored_dps',
                    'points_raw', 'points', 'points_fh', 'points_today', 'price'])
        print('| Monster | Health | Pass | Runs (raw DPS) | Raw DPS | Projectile landed / floored / sheet | Floored DPS | '
              'Points raw | Points (floored) | Placeholder | Price |')
        for n, tag, st, kk in table:
            d = st[n]
            h, p = info.get(n, (None, None))
            nan = float('nan')
            praw = math.sqrt(h * d['raw']) * kk if (h and kk) else nan
            pts = math.sqrt(h * d['dps']) * kk if (h and kk) else nan
            pfh = math.sqrt(h * d['dps']) * k_fh if (h and k_fh and tag == 'strafe') else nan
            price = ''
            priced_here = tag == 'stand' if (n in STAND_TARGETS and stand_pass) else tag == 'strafe'
            if n in KEEP:
                price = f'{p} (kept: {KEEP[n]})'
            elif h and kk and n not in stock and priced_here:
                prices[n] = round(pts, 1)
                price = f'{prices[n]:.1f}'
            runs = ', '.join(f'{x:.1f}' for x in d['runs'])
            print(f'| {n} | {h} | {tag} | {runs} | {d["raw"]:.2f} | {d["pdmg"]} / {d["pfloored"]:.0f} / {d["psheet"]:.0f} | '
                  f'{d["dps"]:.2f} | {praw:.1f} | {pts:.1f} | {p} | {price} |')
            w.writerow([n, h, tag, runs, f'{d["raw"]:.2f}', d['pdmg'], f'{d["pfloored"]:.0f}', f'{d["psheet"]:.0f}', f'{d["dps"]:.2f}',
                        f'{praw:.1f}', f'{pts:.1f}', f'{pfh:.1f}', p, price])
    if a.prices:
        ok = check_prices(a.prices, prices, a.write) and ok
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())


