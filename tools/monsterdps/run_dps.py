"""Measures monster damage per second in UZDoom and prices monsters with the section 8.3 square law.

usage: python tools/monsterdps/run_dps.py <uzdoom.exe> <workdir> [--set calib|targets|all|melee|NAMES] [--stand] [--fit NAMES] [--runs 3]
                                         [--timescale 20] [--maxsecs 90] [--timeout 1800] [--seed N]

Builds monsterdps.pk3 (an 8192-unit square UDMF arena, a test player and a run handler from pk3/), then launches
DOOM2.WAD with Colourful Hell + DRLA Arsenal, Monsters, DRLAX + ch-compat (the project load order) and the test pk3.
Each monster is spawned 300 units (10 m) from the player, who faces it and strafes left and right with erratic
lengths of at most 1 s each way. A run ends when the player has taken 500 damage or after --maxsecs game seconds.
`+i_timescale` runs game time faster than real time; it is a stock UZDoom cvar, so no engine change.
Writes workdir/dps.log (whole console), workdir/dps.csv (one row per run) and prints a points table.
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


def run(exe, work, files, names, a):
    cmd = [exe, '-iwad', os.path.join(a.wads, 'DOOM2.WAD'), '-file', *files, '-config', os.path.join(work, 'dps.ini'),
           '-nosound', '-stdout', '-noactivate', '-skill', '3', '-rngseed', str(a.seed), '-width', '320', '-height', '240',
           '+vid_fullscreen', '0', '+i_pauseinbackground', '0', '+vid_activeinbackground', '1',
           '+vid_lowerinbackground', '0', '+vid_maxfps', '0', '+vid_vsync', '0', '+cl_capfps', '0',
           '+set', 'dpstest_list', ','.join(names), '+set', 'dpstest_runs', str(a.runs),
           '+set', 'dpstest_maxtics', str(int(a.maxsecs * 35)), '+set', 'dpstest_timescale', str(a.timescale), '+set', 'dpstest_stand', '1' if a.stand else '0', '+map', 'DPSARENA']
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
    th.join(2)
    test = stamps['done'] - stamps['begin'] if 'done' in stamps and 'begin' in stamps else None
    lines.append(f'(run took {wall:.1f} s wall, measuring {test} s wall, exit {proc.poll()})')
    print(f'measuring took {test} s of wall time')
    with open(os.path.join(work, 'dps.log'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    return lines, wall


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('work')
    ap.add_argument('--set', default='all')
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--timescale', type=float, default=20)
    ap.add_argument('--maxsecs', type=float, default=90)
    ap.add_argument('--timeout', type=float, default=1800)
    ap.add_argument('--stand', action='store_true', help='the player stands still instead of strafing')
    ap.add_argument('--fit', default='', help='stock monsters to fit the scale on (default: all but Archvile)')
    ap.add_argument('--seed', type=int, default=20261201, help='fixed -rngseed, so a run repeats exactly')
    ap.add_argument('--wads', default=r'D:\dev\DoomDaggerfall\GameResources\wads')
    ap.add_argument('--mods', default=r'D:\dev\DoomDaggerfall\GameMods')
    ap.add_argument('--chcompat', default=r'D:\dev\DoomDaggerfall-build\ch-compat.pk3')
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    info = {n: (h, p) for n, h, p in STOCK + TARGETS}
    if a.set == 'melee':
        names = ['Demon', 'Spectre', 'LostSoul', 'BlackDemon3', 'WhiteDemon2', 'BlackSpectre2', 'Whitespectre2',
                 'BlackLSoul3', 'WhiteLSoul2']
    elif a.set == 'calib':
        names = [n for n, _, _ in STOCK]
    elif a.set == 'targets':
        names = [n for n, _, _ in TARGETS]
    elif a.set == 'all':
        names = [n for n, _, _ in STOCK + TARGETS]
    else:
        names = a.set.split(',')
    pk3 = os.path.join(a.work, 'monsterdps.pk3')
    build_pk3(pk3)
    files = [os.path.join(a.mods, CH)] + [os.path.join(a.mods, n) for n in DRLA] + [a.chcompat, pk3]
    lines, wall = run(a.exe, a.work, files, names, a)
    bad = [l for l in lines if BAD.search(l)]
    for l in bad[:10]:
        print('ERROR', l)
    res = {}
    rows = []
    for l in lines:
        m = re.match(r'DPSTEST result (.*)', l)
        if m:
            d = dict(kv.split('=', 1) for kv in m.group(1).split(' '))
            rows.append(d)
            res.setdefault(d['cls'], []).append(float(d['dps']))
    with open(os.path.join(a.work, 'dps.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['cls', 'run', 'dmg', 'hits', 'tics', 'dps', 'capped', 'dist', 'monhp'])
        w.writeheader()
        w.writerows(rows)
    done = next((l for l in lines if l.startswith('DPSTEST done')), None)
    print(f'wall {wall:.1f} s, timescale {a.timescale}, {len(res)}/{len(names)} monsters measured, done line: {done}')
    for l in lines:
        if l.startswith('DPSTEST missing') or l.startswith('DPSTEST nospawn'):
            print(l)
    # Mean DPS pools the runs: total damage over total time.
    dps = {n: sum(float(r['dmg']) for r in rows if r['cls'] == n) / (sum(int(r['tics']) for r in rows if r['cls'] == n) / 35)
           for n in res}
    # Scale: section 8.3 normalizes on the Former Human, but a Former Human lands so few hits on a strafing player that
    # its DPS is noisy. So the scale is also fitted to the owner-approved stock points (geometric mean of the ratios,
    # the owner-set Arch-vile and monsters with no damage left out), and both are shown.
    fh = dps.get('Zombieman')
    k_fh = 1 / math.sqrt(20 * fh) if fh else None
    fit = a.fit.split(',') if a.fit else [n for n, _, _ in STOCK if n != 'Archvile']
    ratios = [math.log(p / math.sqrt(h * dps[n])) for n, h, p in STOCK if n in fit and dps.get(n)]
    k_fit = math.exp(statistics.mean(ratios)) if ratios else None
    print(f'Former Human DPS {fh}, scale (FH = 1) {k_fh}, scale (fitted on {len(ratios)} stock) {k_fit}')
    with open(os.path.join(a.work, 'points.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['cls', 'health', 'runs_dps', 'dps', 'points_fit', 'points_fh', 'points_today'])
        print('| Monster | Health | Runs (DPS) | Mean DPS | Points (fitted scale) | Points (FH = 1) | Points today |')
        for n in names:
            if n not in res:
                continue
            h, p = info.get(n, (None, None))
            pf = math.sqrt(h * dps[n]) * k_fit if (h and k_fit) else float('nan')
            ph = math.sqrt(h * dps[n]) * k_fh if (h and k_fh) else float('nan')
            runs = ', '.join(f'{x:.1f}' for x in res[n])
            print(f'| {n} | {h} | {runs} | {dps[n]:.2f} | {pf:.1f} | {ph:.1f} | {p} |')
            w.writerow([n, h, runs, f'{dps[n]:.2f}', f'{pf:.1f}', f'{ph:.1f}', p])
    return 0 if done and not bad else 1


if __name__ == '__main__':
    sys.exit(main())
