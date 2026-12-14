# Energy Weapons explosions may hitch with slaughter-sized packs

Priority: unknown
Feature: unknown

From the reviewer of `skillperks` 13 (run 20261204-060240, verified), 2026-12-04.

**What is wrong:** `DoomerfallEnergyBlaster.Explode` (`mods/doomerfall/src/zscript/DoomerfallEnergyBurn.zs`, about lines 118-189) checks every monster in a group box against every explosion, with CheckSight per in-range pair, then damages and burns each caught monster. Burn records are scanned linearly (`DoomerfallBurn.zs:48-59`), so cost grows with caught times burning monsters. It now runs from Energy Weapons 50 on every converting direct hit, including every BFG ray and plasma shot.

**Evidence:** measured only up to 100 real-gun and 400 synthetic targets: a 400-monster 40-hit volley took 4.7 ms on stock and 6.6 ms on DRLA. One unexplained DRLA run had a 15 ms BFG tic, a 28.5 ms volley and a 48 ms single hit. Flame puff drawing (up to 8 actors per explosion) was not measured.

**What it could break:** frame hitches in big fights with energy weapons.

**Confidence:** high that the scaling is in the code; medium that large packs will hitch.
