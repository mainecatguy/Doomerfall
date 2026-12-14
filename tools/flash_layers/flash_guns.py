"""Writes WORKDIR/guns.txt for the engine's -ddflashtest: every DRLA gun with 1 when viewer.takes_ammo_types gives it the
new ammo flashes, else 0.
usage: python flash_guns.py WORKDIR"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprites as S
from viewer import takes_ammo_types

guns = S.guns()
with open(os.path.join(sys.argv[1], 'guns.txt'), 'w') as f:
    f.writelines(f'{n} {int(takes_ammo_types(n))}\n' for n in guns)
print(f'{len(guns)} guns, {sum(map(takes_ammo_types, guns))} take the new flashes')
