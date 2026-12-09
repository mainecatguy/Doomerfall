"""Muzzle off-gassing shimmer samples (shader: tools/offgas/pack). Test tool; nothing here ships.

usage: python tools/offgas/shots.py [--exe UZDOOM] [--work DIR] [--strengths 0,.25,.5,1,2] [--map MAP01]
For each strength: launches UZDoom (through quiet_run, on the hidden desktop), takes FRAMES screenshots one tic apart,
and writes <work>/offgas_<strength>.gif (crop around the plume, 2x) plus <work>/stills.png (first frame of each, side by
side). Logs: <work>/<strength>/log.txt.
"""
import argparse, os, subprocess, sys, zipfile
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
QUIET = r'D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py'
IWAD = r'D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD'
EXE = r'D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe'
W, H = 1280, 720
FRAMES = 24
MUZZLE = (0.5, 0.30)   # plume origin, texture coordinates (y up); just above the pistol's muzzle at screenblocks 12
RADIUS = 0.12


def build_pack(path):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(os.path.join(HERE, 'pack')):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, os.path.join(HERE, 'pack')).replace('\\', '/'))


def launch(exe, work, pack, strength, mapname):
    out = os.path.join(work, f'{strength:g}')
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):
        if old.endswith('.png'):
            os.remove(os.path.join(out, old))
    script = ['wait 70'] + ['screenshot', 'wait 1'] * FRAMES + ['wait 5', 'quit']
    cfg = os.path.join(out, 'shots.cfg')
    with open(cfg, 'w') as f:
        f.write('; '.join(script) + '\n')
    cmd = [exe, '-iwad', IWAD, '-file', pack, '-config', os.path.join(out, 'test.ini'), '-nosound', '-stdout',
           '-skill', '3', '-nomonsters', '-width', str(W), '-height', str(H),
           '+logfile', 'log.txt', '+vid_fullscreen', '0', '+wipetype', '0', '+i_pauseinbackground', '0',
           '+vid_activeinbackground', '1', '+vid_lowerinbackground', '0', '+vid_scalemode', '5',
           '+vid_scale_customwidth', str(W), '+vid_scale_customheight', str(H), '+screenblocks', '12',
           '+screenshot_type', 'png', '+screenshot_dir', out, '+cl_bob', '0', '+cl_rockettrails', '0',
           '+set', 'dd_offgas_strength', str(strength), '+set', 'dd_offgas_radius', str(RADIUS),
           '+set', 'dd_offgas_x', str(MUZZLE[0]), '+set', 'dd_offgas_y', str(MUZZLE[1]),
           '+map', mapname, '+exec', cfg]
    res = subprocess.run([sys.executable, QUIET, '--cwd', out, '--timeout', '60', '--', *cmd], capture_output=True,
                         text=True, errors='replace')
    log = (res.stdout or '') + (res.stderr or '')
    bad = [l for l in log.splitlines() if any(k in l for k in ('Script error', 'Fatal', 'shader', 'Shader', 'GLDEFS'))]
    pngs = sorted(os.path.join(out, x) for x in os.listdir(out) if x.endswith('.png'))
    print(f'strength {strength:g}: {len(pngs)} png' + ('' if not bad else '  LOG: ' + ' / '.join(bad[:4])))
    return pngs


def crop_box():
    cx, cy = MUZZLE[0] * W, (1 - MUZZLE[1]) * H
    half_w, up, down = int(RADIUS * H * 2.2), int(RADIUS * H * 4.2), int(RADIUS * H * 1.2)
    return (int(cx - half_w), int(cy - up), int(cx + half_w), int(cy + down))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe', default=EXE)
    ap.add_argument('--work', default=r'D:\dev\DoomDaggerfall-build\offgas')
    ap.add_argument('--strengths', default='0,.25,.5,1,2')
    ap.add_argument('--map', default='MAP01')
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    pack = os.path.join(a.work, 'offgas-test.pk3')
    build_pack(pack)
    box = crop_box()
    stills = []
    for s in [float(v) for v in a.strengths.split(',')]:
        pngs = launch(a.exe, a.work, pack, s, a.map)
        if not pngs:
            continue
        frames = [Image.open(p).convert('RGB').crop(box) for p in pngs]
        frames = [f.resize((f.width * 2, f.height * 2), Image.NEAREST) for f in frames]
        frames[0].save(os.path.join(a.work, f'offgas_{s:g}.gif'), save_all=True, append_images=frames[1:],
                       duration=1000 // 35, loop=0)
        stills.append((s, frames[0]))
    if stills:
        w, h = stills[0][1].size
        sheet = Image.new('RGB', (w * len(stills), h + 24), (40, 40, 40))
        d = ImageDraw.Draw(sheet)
        for i, (s, f) in enumerate(stills):
            sheet.paste(f, (i * w, 24))
            d.text((i * w + 6, 5), f'strength {s:g}', fill=(255, 255, 160))
        sheet.save(os.path.join(a.work, 'stills.png'))
    print('done:', a.work)


if __name__ == '__main__':
    main()
