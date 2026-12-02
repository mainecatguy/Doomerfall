"""Runs the scripted climbing test in UZDoom (no Daggerfall needed) and checks the results.

usage: python tools/climb/run_test.py <uzdoom.exe> <workdir> [--iwad DOOM.WAD] [--bridge doomerfall_bridge.dll]

Builds the Doomerfall mod pk3s, the test map, and the harnesses into workdir, runs harness parts 1 to 3 minimized
with a private config (about 30 s each), then part 4 (climb speed against the Speed attribute) stock and with
play_drlax.bat's DRLA set, and prints PASS or FAIL for each check.
Part 4 plays Daggerfall's side of the bridge (the fake peer from tools/automatics/automatics_test.py) and writes a
character sheet for each case. The bridge DLL defaults to the one next to uzdoom.exe, else the newest build of it
under D:\\dev\\DoomDaggerfall-build; it must be built from the same source as the engine.
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'tools', 'automatics'))
import automatics_test as at  # noqa: E402  (the fake Daggerfall peer)
WALK_CLIMB = 8.3333 / 3  # Doom's top walking speed (units per tic) / 3, Daggerfall's climb ratio
MODS = r'D:\dev\DoomDaggerfall\GameMods'
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']
SPEED = re.compile(r'CLIMBSPEED speed=(-?\d+) enh=(\d) walk=(-?[\d.]+) climb=(-?[\d.]+)')
# Part 4's cases, in speed.zs's order: (Speed, Climbing effect).
SPEED_CASES = [(0, 0), (50, 0), (100, 0), (0, 1), (100, 1)]


def speed_sheets():
    """One sheet per case: every attribute 50 but Speed, all four climb chances 100, and the Climbing effect flag."""
    sheets = {'off': {}}
    for sp, enh in SPEED_CASES:
        d = {}
        for base in (16, 24):  # DFB_SHEET_STATS_BASE, DFB_SHEET_STATS_LIVE
            for i in range(8):
                d[base + i] = 50
            d[base + 6] = sp  # Speed
        for i in range(4):
            d[150 + i] = 100  # DFB_SHEET_CLIMB_CHANCE
        d[154] = enh  # DFB_SHEET_CLIMB_ENHANCED
        sheets[(sp, enh)] = d
    return sheets


def find_bridge(exe):
    here = os.path.join(os.path.dirname(exe), 'doomerfall_bridge.dll')
    if os.path.exists(here):
        return here
    found = glob.glob(r'D:\dev\DoomDaggerfall-build\*\Release\doomerfall_bridge.dll')
    return max(found, key=os.path.getmtime) if found else None


def any_error(l):
    return 'Script error' in l or 'Fatal' in l or 'error' in l.lower() and 'zscript' in l.lower()


# With DRLA loaded: DRLA's own load-time messages (a "translation" script error from drlax) are not ours and not
# fatal, so only errors in our pk3s, fatal errors, and VM aborts stop the run.
OUR_ERROR = re.compile(r'Script error, "(doomerfall|doomerfall-drla|climbspeed)\.pk3|(doomerfall|doomerfall-drla|climbspeed)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)


def run_part(exe, work, iwad, part, timeout=35, files=None, name=None, is_error=any_error, peer=None):
    files = files or [os.path.join(work, 'doomerfall.pk3'), os.path.join(work, 'climbtest.wad'), os.path.join(work, 'climbharness.pk3')]
    name = name or f'part{part}'
    cmd = [exe, '-iwad', iwad, '-noautoload', '-file', *files, '-config', os.path.join(work, 'climbtest.ini'), '-nosound', '-stdout',
           '-noactivate', '+vid_fullscreen', '0', '+i_pauseinbackground', '0', '+vid_activeinbackground', '1',
           '+vid_lowerinbackground', '0', '+set', 'climbtest_part', str(part), '+map', 'CLIMB01', '-skill', '3']
    cases = list(SPEED_CASES)
    if peer:
        cmd += ['-dfbridge', peer.id, '-dfbridgelog', os.path.join(work, f'{name}-bridge.log')]
        peer.sheet(cases[0])
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 7  # SW_SHOWMINNOACTIVE
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, startupinfo=startup, cwd=work,
                            text=True, encoding='utf-8', errors='replace')
    lines = []
    deadline = time.monotonic() + timeout
    import threading

    def reader():
        for line in proc.stdout:
            lines.append(line.rstrip())
    th = threading.Thread(target=reader, daemon=True)
    th.start()
    while time.monotonic() < deadline and proc.poll() is None:
        if any(f'part{part} done' in l for l in lines) or any(is_error(l) for l in lines):
            break
        if peer:
            peer.pump()
            if cases and len([l for l in lines if SPEED.search(l)]) > len(SPEED_CASES) - len(cases):
                cases.pop(0)  # the harness measured this case: write the next one's sheet
                if cases:
                    peer.sheet(cases[0])
        time.sleep(0.005 if peer else 0.2)
    if proc.poll() is None:
        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
    th.join(2)
    with open(os.path.join(work, f'{name}.log'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    return lines


def field(lines, tag, name):
    for l in lines:
        if l.startswith('CLIMBTEST ' + tag + ' ') or l == 'CLIMBTEST ' + tag:
            m = re.search(r'\b' + name + r'=(-?[\d.]+)', l)
            if m:
                return float(m.group(1))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('work')
    ap.add_argument('--iwad', default=r'D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD')
    ap.add_argument('--bridge', help='doomerfall_bridge.dll built from the same source as uzdoom.exe')
    a = ap.parse_args()
    a.bridge = a.bridge or find_bridge(a.exe)
    print('bridge:', a.bridge)
    at.RULES = speed_sheets()
    os.makedirs(a.work, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py'), os.path.join(a.work, 'doomerfall.pk3')], check=True)
    subprocess.run([sys.executable, os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py'), '--drla', os.path.join(a.work, 'doomerfall-drla.pk3')], check=True)
    subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'climb', 'build_test.py'), a.work], check=True)
    speed_files = [os.path.join(a.work, n) for n in ('climbtest.wad', 'climbspeed.pk3')]
    speed_runs = {
        'stock': [os.path.join(a.work, 'doomerfall.pk3')] + speed_files,
        'drla': [os.path.join(MODS, n) for n in DRLA] + [os.path.join(a.work, n) for n in ('doomerfall.pk3', 'doomerfall-drla.pk3')] + speed_files,
    }
    speed_errors = {'stock': any_error, 'drla': OUR_ERROR.search}
    speed_lines = {}
    for v, fs in speed_runs.items():
        peer = at.Peer(a.bridge)
        try:
            speed_lines[v] = run_part(a.exe, a.work, a.iwad, 4, timeout=90, files=fs, name=f'part4-{v}',
                                      is_error=speed_errors[v], peer=peer)
        finally:
            peer.close()

    lines = run_part(a.exe, a.work, a.iwad, 1) + run_part(a.exe, a.work, a.iwad, 2) + run_part(a.exe, a.work, a.iwad, 3, timeout=90)
    for l in lines:
        if 'CLIMBTEST' in l or 'DFCLIMB' in l or 'error' in l.lower():
            print(l)
    speeds = {}
    for v, ls in speed_lines.items():
        for l in ls:
            if 'CLIMBSPEED' in l or 'error' in l.lower():
                print(v, l)
            m = SPEED.search(l)
            if m:
                speeds[(v, int(m.group(1)), int(m.group(2)))] = (float(m.group(3)), float(m.group(4)))
    walk = lambda v, sp, e=0: speeds[(v, sp, e)][0]
    climb = lambda v, sp, e=0: speeds[(v, sp, e)][1]
    near = lambda x, want, tol: abs(x - want) <= abs(want) * tol
    f = lambda t, n: field(lines, t, n)
    checks = [
        ('starts after pushing about 1 s (36-45 tics after contact)', lambda: 36 <= f('wall', 'start') <= 45),
        ('climbs at Doom walk speed / 3 (within 5%)', lambda: abs(f('wall', 'speed') - WALK_CLIMB) <= WALK_CLIMB * 0.05),
        ('tops out onto the 192-unit wall', lambda: f('wall', 'topped') == 1),
        ('70-degree slope limit on a Daggerfall map', lambda: abs(f('wall', 'steep') - 0.34202) < 1e-4),
        ('holding still sticks to the wall', lambda: abs(f('hold', 'dz')) < 0.5 and f('hold', 'climbing') == 1),
        ('weapon fires while climbing', lambda: f('hold', 'fired') >= 1),
        ('jump lets go and falls to the floor', lambda: f('jump', 'climbing') == 0 and f('jump', 'z') < 1),
        ('strafe moves along the wall without climbing', lambda: f('strafe', 'dy') < -40 and abs(f('strafe', 'dz')) < 1),
        ('skill uses reported', lambda: f('part1 done', 'uses') >= 1),
        ('failed continue roll slips to the ground', lambda: f('slip', 'slip') > f('slip', 'start') >= 0 and f('slip', 'climbing') == 0 and f('slip', 'z') < 1),
        ('75-degree slope is climbed', lambda: f('slope75', 'climbed') == 1 and f('slope75', 'z') > 20),
        ('60-degree slope is walked, not climbed', lambda: f('slope60', 'climbed') == 0 and f('slope60', 'z') > 150),
        ('no climbing off Daggerfall maps', lambda: f('off-wall', 'climbed') == 0),
        ('Doom slope limit restored off Daggerfall maps', lambda: f('off-slope60', 'climbed') == 0 and f('off-slope60', 'z') < 100 and abs(f('off-slope60', 'steep') - 0.70711) < 1e-3),
        ('too-steep staircase (32 risers, 12 treads) is one climb, walking', lambda: f('steepwalk', 'starts') == 1 and f('steepwalk', 'topped') == 1),
        ('too-steep staircase is one climb, running', lambda: f('steeprun', 'starts') == 1 and f('steeprun', 'topped') == 1),
        ('a 64-unit ledge still ends the climb (rests, then a new climb)', lambda: f('ledge64', 'rested') >= 20 and f('ledge64', 'starts') >= 2),
        ('a 24-unit ledge still ends the climb (wider than a 16-unit stair tread)', lambda: f('ledge24', 'rested') >= 20 and f('ledge24', 'starts') >= 2),
        ('failed roll mid-crossing falls, no hop up', lambda: f('cross-slip', 'crossing') == 1 and f('cross-slip', 'slipped') == 1 and f('cross-slip', 'rise') < 2 and f('cross-slip', 'dz') < 0),
        ('Back on a tread climbs down, no hop up', lambda: f('cross-back', 'crossing') == 1 and f('cross-back', 'rise') < 1 and f('cross-back', 'dz') < -5),
        ('a 40-unit ledge with a raised strip at the back still ends the climb', lambda: f('ledge-uneven', 'rested') >= 20 and f('ledge-uneven', 'starts') >= 2),
        ('strafing mid-crossing on steep stairs is not held in place', lambda: f('tread-strafe', 'crossing') == 1 and (abs(f('tread-strafe', 'dy')) > 5 or f('tread-strafe', 'climbing') == 0 and abs(f('tread-strafe', 'dz')) > 5)),
    ]
    # Part 4: climbing follows the Speed attribute as walking does (owner, 2026-11-27:
    # gamedesign/decisions/20261127-speed-scales-climbing-owner.md). Climb = walk / 3, x2 with a Climbing effect.
    for v in speed_runs:
        checks.append((f'{v}: part 4 ran without errors in our scripts', lambda v=v: not any(speed_errors[v](l) for l in speed_lines[v])))
        for sp in (0, 50, 100):
            checks.append((f'{v}: Speed {sp} climbs at its walk speed / 3 (within 2%)', lambda v=v, sp=sp: near(climb(v, sp), walk(v, sp) / 3, 0.02)))
        for sp, ratio in ((0, 0.75), (100, 1.25)):
            checks.append((f'{v}: Speed {sp} walks at {ratio}x Speed 50 (within 1%)', lambda v=v, sp=sp, ratio=ratio: near(walk(v, sp), walk(v, 50) * ratio, 0.01)))
        for sp in (0, 100):
            checks.append((f'{v}: Climbing effect doubles it at Speed {sp} (walk / 3 x 2, within 2%)', lambda v=v, sp=sp: near(climb(v, sp, 1), walk(v, sp, 1) / 3 * 2, 0.02)))
    failed = 0
    for name, check in checks:
        try:
            ok = bool(check())
        except (TypeError, KeyError):
            ok = False
        failed += not ok
        print(('PASS ' if ok else 'FAIL ') + name)
    print(f'{len(checks) - failed}/{len(checks)} passed')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
