"""Muzzle shimmer and smoke samples (shaders: tools/offgas/pack). Test tool; nothing here ships.

usage: python tools/offgas/shots.py [--set shimmer|smoke] [--runs SPEC] [--exe UZDOOM] [--work DIR] [--map MAP01]
  --set shimmer   shimmer strengths 0, .1, .25, .5, .75, 1
  --set modes     smoke looks at amount 1: grey, thick white, thin blue-grey, soot, sheen, soot with sheen
  --set puffs     subtle shot puffs, alone and over the plume
  --set world     lingering world smoke sprites, and the additive firing puff
  --set build     world smoke building up over 5 s of fire, then seen from 160 units back
  --set smoke     smoke amounts 0, .25, .5, 1; smoke 1 with shimmer .5; smoke 1 in a dark room; thick smoke
  --runs SPEC     your own runs: "name:shimmer=.5,smoke=1,light=.3,thick=.03;name2:..."
For each run: launches UZDoom (through quiet_run, on the hidden desktop), takes screenshots STEP tics apart, and writes
<work>/<name>.gif (crop around the plume, 2x) plus <work>/stills.png (first frame of each run, side by side).
Logs: <work>/<name>/log.txt.
"""
import argparse, os, subprocess, sys, zipfile
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
QUIET = r'D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py'
IWAD = r'D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD'
EXE = r'D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe'
W, H = 1280, 720
MUZZLE = (0.5, 0.30)   # plume origin, texture coordinates (y up); just above the pistol's muzzle at screenblocks 12
RADIUS = 0.12
SETS = {
    # name: (runs, frames, tics between frames)
    'shimmer': ('offgas_0:shimmer=0;offgas_0.1:shimmer=.1;offgas_0.25:shimmer=.25;offgas_0.5:shimmer=.5;'
                'offgas_0.75:shimmer=.75;offgas_1:shimmer=1', 24, 1),
    'smoke': ('smoke_0:smoke=0;smoke_0.25:smoke=.25;smoke_0.5:smoke=.5;smoke_1:smoke=1;'
              'smoke_1_shimmer_0.5:smoke=1,shimmer=.5;smoke_1_dark:smoke=1,light=.25;smoke_1_thick:smoke=1,thick=.06',
              40, 2),
    # Smoke modes for weapon materials to mix from (all at amount 1).
    'modes': ('grey:smoke=1;'
              'white_thick:smoke=1,r=.9,g=.9,b=.88,dens=.95,thick=.045;'
              'blue_thin:smoke=1,r=.55,g=.62,b=.75,dens=.5;'
              'soot:smoke=1,r=.1,g=.09,b=.08,dens=.95;'
              'sheen:smoke=1,sheen=.6;'
              'soot_sheen:smoke=1,r=.12,g=.11,b=.1,dens=.9,sheen=.7', 40, 2),
    # Shot puffs, subtle (a shot every 1.2 s).
    'puffs': ('puff_only:puff=.35;puff_grey:puff=.35,smoke=.5;puff_white:puff=.35,smoke=.5,r=.9,g=.9,b=.88,dens=.95;'
              'puff_soot:puff=.4,smoke=.5,r=.1,g=.09,b=.08,dens=.95;puff_strong:puff=.6,smoke=.5', 48, 2),
    # Lingering world smoke sprites (a shot every 1.2 s), and the additive firing puff behind the flash.
    'world': ('world_faint:world=.08;world_soft:world=.14;world_add:world=.07,wstyle=1;'
              'world_dark:world=.10,wstyle=2;world_with_plume:world=.10,smoke=.5;'
              'firing_puff_add:puff=.35,padd=1;world_and_puff:world=.10,puff=.3,padd=1', 60, 3),
    # Smoke building up over sustained fire, then the camera backs off to see the cloud from a distance.
    # Fire 5 s, back off 160 units over 2 s, watch it linger.
    'build': ('build_rifle:world=.08,build=1,period=.25,fire=5,back=160,wlife=4;'
              'build_slow:world=.08,build=1,period=.6,fire=5,back=160,wlife=4;'
              'build_soot:world=.07,build=1,wstyle=2,period=.25,fire=5,back=160,wlife=4;'
              'build_add:world=.04,build=1,wstyle=1,period=.25,fire=5,back=160,wlife=4', 100, 5),
}
KEYS = {'shimmer': 'dd_offgas_strength', 'smoke': 'dd_smoke_amount', 'light': 'dd_smoke_light',
        'thick': 'dd_smoke_thickness', 'dens': 'dd_smoke_density', 'sheen': 'dd_smoke_sheen',
        'puff': 'dd_smoke_puff', 'padd': 'dd_smoke_puff_add', 'world': 'dd_wsmoke', 'wstyle': 'dd_wsmoke_style',
        'wlife': 'dd_wsmoke_life', 'build': 'dd_wsmoke_build', 'bstep': 'dd_wsmoke_step', 'fire': 'dd_wsmoke_fire',
        'back': 'dd_wsmoke_back', 'period': 'dd_smoke_puff_period', 'r': 'dd_smoke_r', 'g': 'dd_smoke_g', 'b': 'dd_smoke_b'}


def parse_runs(spec):
    runs = []
    for part in filter(None, spec.split(';')):
        name, _, kv = part.partition(':')
        cvars = {}
        for item in filter(None, kv.split(',')):
            k, _, v = item.partition('=')
            cvars[KEYS[k.strip()]] = float(v)
        runs.append((name.strip(), cvars))
    return runs


def build_pack(path):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(os.path.join(HERE, 'pack')):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, os.path.join(HERE, 'pack')).replace('\\', '/'))


def launch(exe, work, pack, name, cvars, frames, step, mapname):
    out = os.path.join(work, name)
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):
        if old.endswith('.png'):
            os.remove(os.path.join(out, old))
    script = ['wait 70'] + ['screenshot', f'wait {step}'] * frames + ['wait 5', 'quit']
    cfg = os.path.join(out, 'shots.cfg')
    with open(cfg, 'w') as f:
        f.write('; '.join(script) + '\n')
    sets = []
    for k, v in {'dd_offgas_radius': RADIUS, 'dd_offgas_x': MUZZLE[0], 'dd_offgas_y': MUZZLE[1], **cvars}.items():
        sets += ['+set', k, str(v)]
    cmd = [exe, '-iwad', IWAD, '-file', pack, '-config', os.path.join(out, 'test.ini'), '-nosound', '-stdout',
           '-skill', '3', '-nomonsters', '-width', str(W), '-height', str(H),
           '+logfile', 'log.txt', '+vid_fullscreen', '0', '+wipetype', '0', '+i_pauseinbackground', '0',
           '+vid_activeinbackground', '1', '+vid_lowerinbackground', '0', '+vid_scalemode', '5',
           '+vid_scale_customwidth', str(W), '+vid_scale_customheight', str(H), '+screenblocks', '12',
           '+screenshot_type', 'png', '+screenshot_dir', out, '+cl_bob', '0',
           '+vid_vsync', '0', '+vid_maxfps', '1000', '+cl_capfps', '0', *sets, '+map', mapname, '+exec', cfg]
    res = subprocess.run([sys.executable, QUIET, '--cwd', out, '--timeout', '90', '--', *cmd], capture_output=True,
                         text=True, errors='replace')
    log = (res.stdout or '') + (res.stderr or '')
    bad = [l for l in log.splitlines() if any(k in l for k in ('Script error', 'Fatal', 'shader', 'Shader', 'GLDEFS'))]
    pngs = sorted(os.path.join(out, x) for x in os.listdir(out) if x.endswith('.png'))
    print(f'{name}: {len(pngs)} png' + ('' if not bad else '  LOG: ' + ' / '.join(bad[:4])))
    return pngs


def save_anim(imgs, base, ms):
    """<base>.gif with one palette shared by every frame and no dithering (a palette per frame flickered and made flat
    near-white patches in bright smoke), and <base>.apng.png, lossless."""
    w, h = imgs[0].size
    strip = Image.new('RGB', (w, h * min(len(imgs), 8)))
    for i, f in enumerate(imgs[::max(1, len(imgs) // 8)][:8]):
        strip.paste(f, (0, i * h))
    pal = strip.quantize(256, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in imgs]
    q[0].save(base + '.gif', save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=False)
    imgs[0].save(base + '.apng.png', save_all=True, append_images=imgs[1:], duration=ms, loop=0)


def crop_box():
    cx, cy = MUZZLE[0] * W, (1 - MUZZLE[1]) * H
    half_w, up, down = int(RADIUS * H * 2.2), int(RADIUS * H * 4.2), int(RADIUS * H * 1.2)
    return (int(cx - half_w), int(cy - up), int(cx + half_w), int(cy + down))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe', default=EXE)
    ap.add_argument('--work', default=r'D:\dev\DoomDaggerfall-build\offgas')
    ap.add_argument('--set', choices=sorted(SETS), default='shimmer')
    ap.add_argument('--runs', default='')
    ap.add_argument('--map', default='MAP01')
    a = ap.parse_args()
    spec, frames, step = SETS[a.set]
    runs = parse_runs(a.runs or spec)
    os.makedirs(a.work, exist_ok=True)
    pack = os.path.join(a.work, 'offgas-test.pk3')
    build_pack(pack)
    box = (0, 0, W, H) if a.set == 'build' else (340, 150, 940, 620) if a.set == 'world' else crop_box()   # world smoke spreads wider than the plume
    stills = []
    for name, cvars in runs:
        pngs = launch(a.exe, a.work, pack, name, cvars, frames, step, a.map)
        if not pngs:
            continue
        imgs = [Image.open(p).convert('RGB').crop(box) for p in pngs]
        if a.set == 'build':   # whole screen, half size
            imgs = [f.resize((f.width // 2, f.height // 2), Image.LANCZOS) for f in imgs]
        elif a.set != 'world':   # the wide world crop is big enough at 1x
            imgs = [f.resize((f.width * 2, f.height * 2), Image.NEAREST) for f in imgs]
        save_anim(imgs, os.path.join(a.work, name), 1000 * step // 35)
        stills.append((name, imgs[len(imgs) // 2]))
    if stills:
        w, h = stills[0][1].size
        sheet = Image.new('RGB', (w * len(stills), h + 24), (40, 40, 40))
        d = ImageDraw.Draw(sheet)
        for i, (name, f) in enumerate(stills):
            sheet.paste(f, (i * w, 24))
            d.text((i * w + 6, 5), name, fill=(255, 255, 160))
        sheet.save(os.path.join(a.work, 'stills.png'))
    print('done:', a.work)


if __name__ == '__main__':
    main()
