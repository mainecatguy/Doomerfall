"""Prints decompose.NOT_FLASH's outlines as C++ row spans for UZDoom/src/dd_flash.cpp (PIL's polygon fill, row by row), so the
game fills exactly the pixels the Python does. usage: python hint_spans.py   (paste the output over the table in dd_flash.cpp)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import decompose as D

for frame in D.NOT_FLASH:
    m = D.not_flash_area(frame, (480, 640)); rows = []
    for y in np.nonzero(m.any(1))[0]:
        xs = np.nonzero(m[y])[0]; runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        rows.append((int(y), [(int(r[0]), int(r[-1])) for r in runs]))
    full = next(y for y, sp in rows if sp == [(0, 639)])
    assert all(sp == [(0, 639)] for y, sp in rows if y >= full) and rows[-1][0] == 479
    assert all(len(sp) == 1 for y, sp in rows if y < full)
    spans = ', '.join(f'{{{sp[0][0]}, {sp[0][1]}}}' for y, sp in rows if y < full)
    print(f'\t{{"{frame}", {rows[0][0]}, {full}, {{{spans}}}}},')
