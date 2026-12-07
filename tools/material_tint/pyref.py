"""Time material_tint_F14.py on one gun's frames and write reference outputs (raw RGBA) for the C++ diff.
usage: python pyref.py GUN MATERIAL OUTDIR [--crop] [--limit N]"""
import os, sys, json, time, importlib.util
import numpy as np
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'material_tint_F14.py')
spec = importlib.util.spec_from_file_location('mt', REF); mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
here = os.path.dirname(os.path.abspath(__file__))
survey = json.load(open(os.path.join(here, 'survey.json')))
png = {}
for root in [r'D:\dev\DoomDaggerfall\GameMods\ExtractedData\DoomRL_Arsenal_1.1.5', r'D:\dev\DoomDaggerfall\GameMods\ExtractedData\DRLAX_1.2b']:
    for dp, _, fs in os.walk(os.path.join(root, 'sprites')):
        for f in fs:
            if f.lower().endswith('.png'): png.setdefault(f[:-4].upper(), os.path.join(dp, f))
gun, mat, out = sys.argv[1], sys.argv[2], sys.argv[3]
crop = '--crop' in sys.argv
os.makedirs(out, exist_ok=True)
g = next(x for x in survey if x['gun'] == gun)
lumps = [r[0] for r in g['pick']] + [r[0] for r in g['fpv'] if r[0] in png]
t_all = 0; rows = []
for k in lumps:
    im, _ = mt.load_png(png[k])
    if crop:
        bb = im.getchannel('A').getbbox()
        if bb: im = im.crop(bb)
    t = time.perf_counter(); o = mt.tint(im, mat); dt = time.perf_counter() - t; t_all += dt
    a = np.array(im.convert('RGBA')); b = np.array(o.convert('RGBA'))
    a.tofile(os.path.join(out, f'{k}.in.rgba')); b.tofile(os.path.join(out, f'{k}.ref.rgba'))
    rows.append((k, im.size[0], im.size[1]))
    print(f'{k} {im.size[0]}x{im.size[1]} {dt * 1000:.0f} ms')
open(os.path.join(out, 'list.txt'), 'w').write(''.join(f'{k} {w} {h}\n' for k, w, h in rows))
print(f'{gun} {mat}: {len(lumps)} sprites, python total {t_all * 1000:.0f} ms')
