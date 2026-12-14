# Daggerfall's damage bonus always rounds down, so small pellets lose part of it

Priority: medium
Feature: Damage numbers and damage types

`UZDoom/src/dd_bridge.cpp` line 1423 turns each hit's damage times its bonus into a whole number with `int(...)`, which always rounds down. Small pellets lose the most: in the ammo merge check (2026-12-14) Moonstone Fine Buckshot did 120% of Regular with real Daggerfall, not its 130%, because each 5 damage pellet did 6 instead of 6.5. The same happens to gun materials and every other bonus on shotguns. A plain 5 damage pellet with +10% gets nothing. Confidence high (measured with a test gun of 10 damage pellets, not a DRLA shotgun).
