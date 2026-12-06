"""Rifles 02 test: fires each Doomerfall rifle in UZDoom and checks damage, ammo use, reloads and the Rifles skill.

usage: python tools/rifles/run_rifles_test.py <uzdoom.exe> <workdir> [--iwad WAD] [--mods DIR] [--modcompat DIR]

Builds doomerfall.pk3 and modcompat.pk3 into workdir and runs DOOM.WAD E1M1 with +set dd_rifles_test 1
(mods/doomerfall/src/zscript/DoomerfallRiflesTest.zs) three times, each through quiet_run.py with a private config:
  stock   doomerfall.pk3 only: the four always-present rifles.
  drla    the DRLA set + doomerfall.pk3: the four rifles and DRLA's Battle Rifle for the DPS comparison.
  schism  the patched Schism copies (--modcompat, made by scripts/modcompat/patch_mods.py) + the DRLA set +
          doomerfall.pk3 + doomerfall-drla.pk3 + modcompat.pk3: adds the Heavy Rifle. Skipped when the patched copies are missing.
Checks per gun: every shot hits, each hit is within the gun's damage x 1d3 range, the magazine drops one per shot,
reloads take bullets from the reserve 1:1, the gun counts for the Rifles skill, and the measured cycle (two magazines
and two reloads) is the frame count the notes give (plus at most one tic per shot from the test's state stepping).
"""
import argparse
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUIET = r'D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py'
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']
BAD = re.compile(r'Script error, "(doomerfall|modcompat)\.pk3|(doomerfall|modcompat)\.pk3:zscript/\S+, line \d+|\bFatal error|'
                 r'VM execution aborted', re.I)
RIFLES_SLOT = 8
# gun: (damage per shot before the 1d3 roll, magazine, cycle tics for two magazines with their reloads)
# Cycle per magazine = shots x shot tics + reload tics (work/notes/20261206-024703.md).
GUNS = {
    'DoomerfallBoltActionRifle': (38, 5, 2 * (5 * 37 + 43)),
    'DoomerfallInfantryRifle': (12, 8, 2 * (7 * 12 + 10 + 21)),
    'DoomerfallLeverActionRifle': (24, 10, 2 * (10 * 22 + 8 + 10 * 6)),
    'DoomerfallHuntingRifle': (22, 10, 2 * (10 * 14 + 36)),
}


def run(exe, work, iwad, files, name, timeout):
    log = os.path.join(work, name + '.log')
    cmd = [sys.executable, QUIET, '--timeout', str(timeout), '--cwd', work, '--', exe, '-iwad', iwad, '-file', *files,
           '-config', os.path.join(work, name + '.ini'), '-nomonsters', '+i_pauseinbackground', '0',
           '+vid_activeinbackground', '1', '+vid_lowerinbackground', '0',
           '+set', 'dd_rifles_test', '1', '-skill', '3', '+map', 'E1M1']
    out = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
    with open(log, 'w', encoding='utf-8') as f:
        f.write(out)
    return out.splitlines()


def fields(line):
    return dict(kv.split('=', 1) for kv in line.split() if '=' in kv)


def check_run(name, lines, expect, checks):
    checks.append((f'{name}: no script errors', not any(BAD.search(l) for l in lines),
                   [l for l in lines if BAD.search(l)][:3]))
    checks.append((f'{name}: test finished', any('RIFLESTEST done' in l for l in lines), None))
    summaries = {}
    for l in lines:
        if 'RIFLESTEST summary' in l:
            f = fields(l)
            summaries[f['gun']] = f
            print(l.strip())
    for gun in expect:
        s = summaries.get(gun)
        checks.append((f'{name}: {gun} was fired through two magazines', s is not None, None))
        if not s:
            continue
        loaded = [fields(l) for l in lines if 'RIFLESTEST loaded' in l and f'gun={gun} ' in l]
        mags = [int(fields(l)['mag']) for l in lines if 'RIFLESTEST mag ' in l and f'gun={gun} ' in l]
        hits = [int(fields(l)['damage']) for l in lines if 'RIFLESTEST hit ' in l and f'gun={gun} ' in l]
        shots, nhits = int(s['shots']), int(s['hits'])
        if gun == 'RLBattleRifle':
            continue  # The DPS baseline: an Automatics gun, measured only for the comparison.
        checks.append((f'{name}: {gun} counts for the Rifles skill',
                       bool(loaded) and loaded[0]['slot'] == str(RIFLES_SLOT) and loaded[0]['rifle'] == '1', loaded[:1]))
        if gun not in GUNS:
            continue
        dmg, mag, cycle = GUNS[gun]
        checks.append((f'{name}: {gun} first reload fills the magazine from bullets',
                       bool(loaded) and loaded[0]['mag'] == str(mag) and loaded[0]['reserve'] == str(200 - mag), loaded[:1]))
        checks.append((f'{name}: {gun} fires {2 * mag} shots and every one hits', shots == 2 * mag and nhits == shots,
                       (shots, nhits)))
        checks.append((f'{name}: {gun} each hit is {dmg} x 1d3', bool(hits) and all(dmg <= h <= 3 * dmg for h in hits),
                       sorted(set(hits))))
        # Magazine goes down one per shot, and the reserve pays for every round loaded (3 magazines in all).
        drops = sum(1 for a, b in zip([mag] + mags, mags) if b == a - 1)
        checks.append((f'{name}: {gun} magazine drops one per shot', drops == 2 * mag, (drops, mags[:24])))
        checks.append((f'{name}: {gun} reserve paid for 3 magazines', s['reserve'] == str(200 - 3 * mag), s['reserve']))
        c = int(s['cycle'])
        checks.append((f'{name}: {gun} cycle is {cycle} tics (+ at most 1 per shot)', cycle <= c <= cycle + shots + 2, c))
    return summaries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('work')
    ap.add_argument('--iwad', default=r'D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD')
    ap.add_argument('--mods', default=r'D:\dev\DoomDaggerfall\GameMods')
    ap.add_argument('--modcompat', default=r'D:\dev\DoomDaggerfall-build\modcompat')
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    mod = os.path.join(a.work, 'doomerfall.pk3')
    compat = os.path.join(a.work, 'modcompat.pk3')
    drla_mod = os.path.join(a.work, 'doomerfall-drla.pk3')  # Defines DoomerfallPlayer, which modcompat's KEYCONF needs.
    subprocess.run([sys.executable, os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py'), '--drla', drla_mod], check=True)
    subprocess.run([sys.executable, os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py'), mod], check=True)
    subprocess.run([sys.executable, os.path.join(REPO, 'scripts', 'modcompat', 'build_pk3.py'), compat], check=True)
    checks = []
    drla_files = [os.path.join(a.mods, f) for f in DRLA]

    check_run('stock', run(a.exe, a.work, a.iwad, [mod], 'stock', 100), list(GUNS), checks)
    drla = check_run('drla', run(a.exe, a.work, a.iwad, drla_files + [mod], 'drla', 140), list(GUNS) + ['RLBattleRifle'],
                     checks)
    schism = [os.path.join(a.modcompat, n) for n in ('schism-dfc.pk3', 'schism-patch-dfc.pk3')]
    schism = [p for p in schism if os.path.exists(p)]
    if schism:
        s = check_run('schism', run(a.exe, a.work, a.iwad, schism + drla_files + [mod, drla_mod, compat], 'schism', 170),
                      ['DoomerfallHeavyRifle'], checks)
        h = s.get('DoomerfallHeavyRifle')
        if h:
            # Point-blank 40 never reaches the 256-unit target; the round is random(50,80) x 1d3, so 50..240.
            hits = [int(fields(l)['damage']) for l in open(os.path.join(a.work, 'schism.log'), encoding='utf-8')
                    if 'RIFLESTEST hit ' in l and 'gun=DoomerfallHeavyRifle ' in l]
            checks.append(('schism: Heavy Rifle hits are Schism\'s random(50,80) x 1d3', bool(hits) and all(50 <= x <= 240 for x in hits),
                           sorted(set(hits))[:10]))
    else:
        print('SKIP schism: no patched Schism copies in', a.modcompat)
    br = drla.get('RLBattleRifle')
    if br:
        print('Battle Rifle per 100 tics (measured):', br['per100tics'])

    for label, ok, detail in checks:
        print(('PASS ' if ok else 'FAIL ') + label + ('' if ok or detail is None else f'  (got {detail})'))
    failed = sum(1 for _, ok, _ in checks if not ok)
    print('RESULT', 'PASS' if not failed else f'FAIL ({failed})')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
