"""Weapon heat check (test tool; zscript/DoomerfallHeat.zs). Builds doomerfall.pk3, launches UZDoom on the hidden
desktop with DRLA on DOOM.WAD E1M1, holds fire for --fire seconds, then waits --cool seconds, taking screenshots.
Prints the logged heat each second and any script or shader errors.

usage: python tools/heat/run.py [--exe UZDOOM] [--work DIR] [--gun RLChaingun] [--fire 15] [--cool 10]
                                [--shots N] [--nodrla] [--set cvar=value ...]
"""
import argparse, os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUIET = r'D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py'
IWAD = r'D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD'
MODS = r'D:\dev\DoomDaggerfall\GameMods'
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe', default=r'D:\dev\DoomDaggerfall-build\uzdoom-heat\Release\uzdoom.exe')
    ap.add_argument('--work', default=r'D:\dev\DoomDaggerfall-build\heat-test')
    ap.add_argument('--gun', default='RLChaingun')
    ap.add_argument('--fire', type=float, default=15)
    ap.add_argument('--cool', type=float, default=10)
    ap.add_argument('--shots', type=int, default=0, help='screenshots, spread over fire and cooling')
    ap.add_argument('--nodrla', action='store_true')
    ap.add_argument('--name', default='run')
    ap.add_argument('--set', nargs='*', default=[])
    ap.add_argument('--calibrate', help='with --cycle: write measured rates to this HEATRATE file')
    ap.add_argument('--cycle', type=int, default=0, help='instead: fire each of N guns for 3 s in turn (weapnext)')
    a = ap.parse_args()
    out = os.path.join(a.work, a.name)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.png') or f == 'log.txt':
            os.remove(os.path.join(out, f))
    pk3 = os.path.join(a.work, 'doomerfall.pk3')
    subprocess.check_call([sys.executable, os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py'), pk3],
                          stdout=subprocess.DEVNULL)
    files = [] if a.nodrla else [os.path.join(MODS, m) for m in DRLA]
    files.append(pk3)
    if not a.nodrla:
        drla = os.path.join(a.work, 'doomerfall-drla.pk3')
        subprocess.check_call([sys.executable, os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py'), '--drla',
                               drla], stdout=subprocess.DEVNULL)
        files.append(drla)
    fire, cool = int(a.fire * 35), int(a.cool * 35)
    script = ['wait 105', '+attack']
    if a.shots:
        step = max(1, (fire + cool) // a.shots)
        t = 0
        while t < fire + cool:
            if t <= fire < t + step:
                script += [f'wait {fire - t}', '-attack', f'wait {t + step - fire}']
            else:
                script += [f'wait {step}']
            script += ['screenshot']
            t += step
        if fire >= t:
            script += ['-attack']
    else:
        script += [f'wait {fire}', '-attack', f'wait {cool}']
    if a.cycle:
        script = ['wait 105'] + ['+attack', f'wait {fire}', '-attack', 'wait 35', 'weapnext', 'wait 70'] * a.cycle
    script += ['wait 5', 'quit']
    cfg = os.path.join(out, 'run.cfg')
    with open(cfg, 'w') as f:
        f.write('; '.join(script) + '\n')
    sets = []
    for kv in ['dd_heat_test=' + a.gun, 'dd_heat_test_readout=1'] + a.set:
        k, _, v = kv.partition('=')
        sets += ['+set', k, v]
    cmd = [a.exe, '-iwad', IWAD, '-noautoload', '-file', *files, '-config', os.path.join(out, 'test.ini'), '-nosound',
           '-stdout', '-skill', '3', '-nomonsters', '-width', '1280', '-height', '720', '+logfile', 'log.txt',
           '+vid_fullscreen', '0', '+wipetype', '0', '+i_pauseinbackground', '0', '+vid_activeinbackground', '1',
           '+vid_lowerinbackground', '0', '+vid_scalemode', '5', '+vid_scale_customwidth', '1280',
           '+vid_scale_customheight', '720', '+screenblocks', '12', '+screenshot_type', 'png', '+screenshot_dir', out,
           *sets, '+map', 'E1M1', '+exec', cfg]
    timeout = int(a.fire + a.cool + 60 + a.cycle * (a.fire + 3))
    res = subprocess.run([sys.executable, QUIET, '--cwd', out, '--timeout', str(timeout), '--', *cmd],
                         capture_output=True, text=True, errors='replace')
    log = (res.stdout or '') + (res.stderr or '')
    logf = os.path.join(out, 'log.txt')
    if os.path.exists(logf):
        log += open(logf, errors='replace').read()
    lines = log.splitlines()
    bad = [l + ' | ' + (lines[i + 1] if i + 1 < len(lines) else '') for i, l in enumerate(lines)
           if re.search(r'Script error|Fatal|shader|Shader|GLDEFS|error', l)]
    for l in dict.fromkeys(bad):
        print('LOG:', l)
    for l in dict.fromkeys(l for l in log.splitlines() if l.startswith('heat')):
        print(l)
    if a.calibrate:
        rows = []
        for l in lines:
            m = re.match(r'heat rate: (\w+) used (\d+) first (\d+) last (\d+) gap (\d+)', l)
            if m and int(m.group(4)) > int(m.group(3)):
                used, span, gap = int(m.group(2)), (int(m.group(4)) - int(m.group(3))) / 35, int(m.group(5)) / 35
                rows.append(f'{m.group(1)} {used / span:.3f} {gap:.2f}')
        nl = chr(10)
        with open(a.calibrate, 'w', newline=nl) as f:
            f.write('// Measured by tools/heat/run.py --calibrate: weapon class, sustained ammo per second while the' + nl +
                    '// trigger is held (magazine reloads included), longest pause between shots in seconds.' + nl)
            f.write(nl.join(dict.fromkeys(rows)) + nl)
        print(nl.join(rows))
    print('exit', res.returncode, 'pngs', len([f for f in os.listdir(out) if f.endswith('.png')]))


if __name__ == '__main__':
    main()
