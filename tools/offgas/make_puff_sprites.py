"""Draws the world smoke-puff sprites DSMKA0-DSMKD0 into pack/sprites (original procedural art, ours to commit).

usage: python tools/offgas/make_puff_sprites.py
Four soft, lumpy puffs, 96x96, light grey with the density in the alpha channel. Offsets (grAb) are the centre.
"""
import os, struct
import numpy as np
from PIL import Image, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'pack', 'sprites')
S = 96


def vnoise(x, y, seed):
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)

    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 1442695041) & 0xffffffff
        n = (n ^ (n >> 13)) * 1274126177 & 0xffffffff
        return (n & 0xffff) / 65535.0
    return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v


def fbm(x, y, seed, octaves=4):
    t, a, f = 0.0, 0.5, 1.0
    for o in range(octaves):
        t = t + a * vnoise(x * f, y * f, seed + o * 17)
        a, f = a * 0.5, f * 2.0
    return t / 0.9375


def puff(seed):
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    x, y = (xx - S / 2) / (S / 2), (yy - S / 2) / (S / 2)
    wx, wy = fbm(x * 2 + 3, y * 2, seed + 100), fbm(x * 2, y * 2 + 5, seed + 200)
    r = np.sqrt((x + (wx - 0.5) * 0.5) ** 2 + (y + (wy - 0.5) * 0.5) ** 2)
    n = fbm(x * 3 + wx * 1.5, y * 3 + wy * 1.5, seed)
    body = np.exp(-4.0 * r * r) * (0.45 + 0.55 * np.clip((n - 0.2) / 0.55, 0, 1))
    body *= np.clip((1 - r) / 0.25, 0, 1)                     # nothing reaches the sprite edge
    a = np.clip(body * 1.15, 0, 1)
    shade = 190 + 50 * n                                       # folds a little lighter
    rgba = np.dstack([shade, shade, shade * 1.02, a * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def main():
    os.makedirs(OUT, exist_ok=True)
    info = PngImagePlugin.PngInfo()
    info.add(b'grAb', struct.pack('>ii', S // 2, S // 2))
    for i, letter in enumerate('ABCD'):
        puff(7 + i * 31).save(os.path.join(OUT, f'DSMK{letter}0.png'), pnginfo=info)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
