"""Checks the heat engine change stays inactive without Doomerfall: startup check (-norun, exit 1337), stock DOOM.WAD
E1M1, and E1M1 with the DRLA set from play_drlax.bat (bloom, SSAO, lens on), each run 10 s with a screenshot.
usage: python tools/heat/stock_check.py [--exe UZDOOM] [--work DIR]"""
import argparse, os, subprocess, sys

QUIET = r'D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py'
IWAD = r'D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD'
MODS = r'D:\dev\DoomDaggerfall\GameMods'
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']
BG = ['+i_pauseinbackground', '0', '+vid_activeinbackground', '1', '+vid_lowerinbackground', '0']


def run(exe, out, name, args, timeout=60):
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'q.cfg'), 'w') as f:
        f.write('wait 350; screenshot; quit\n')
    cmd = [exe, '-iwad', IWAD, '-config', os.path.join(d, 't.ini'), '-nosound', '-stdout', '+screenshot_dir', d, *args]
    r = subprocess.run([sys.executable, QUIET, '--cwd', d, '--timeout', str(timeout), '--', *cmd], capture_output=True,
                       text=True, errors='replace')
    log = (r.stdout or '') + (r.stderr or '')
    bad = sorted(set(l for l in log.splitlines() if any(k in l for k in ('Fatal', 'Shader compile', 'GLDEFS'))))
    pngs = [f for f in os.listdir(d) if f.endswith('.png')]
    print(f'{name}: exit {r.returncode}, {len(pngs)} screenshot(s)' + ('' if not bad else ' ' + ' / '.join(bad[:3])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe', default=r'D:\dev\DoomDaggerfall-build\uzdoom-heat\Release\uzdoom.exe')
    ap.add_argument('--work', default=r'D:\dev\DoomDaggerfall-build\heat-test\stock')
    a = ap.parse_args()
    run(a.exe, a.work, 'norun', ['-norun'])
    run(a.exe, a.work, 'stock-e1m1', [*BG, '+map', 'E1M1', '+exec', 'q.cfg'])
    run(a.exe, a.work, 'drla-e1m1', ['-file', *[os.path.join(MODS, m) for m in DRLA], '-skill', '3', *BG, '+gl_bloom',
                                     '1', '+gl_ssao', '2', '+gl_lens', '1', '+map', 'E1M1', '+exec', 'q.cfg'], 120)


if __name__ == '__main__':
    main()
