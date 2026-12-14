# Map-change autosave may leave dungeon ammo untiered

Priority: medium
Feature: unknown
Summary: Verdict: confirmed in play 2026-12-12; fix waits on the owner.

Source: 20261204-032859-r1-bugfix (card 08.sonnet.ammo-tier-on-map-load.md)

**What is wrong:** Loading a dungeon map-change autosave probably leaves its map ammo pickups as plain, untiered Doom ammo.

**Evidence:** In a town into Privateer's Hold run, the autosave committed (console log line 3733) during the arrival freeze, while 37 pickups were still unconverted; the first tier roll came after it (line 3735). The waiting list is held in DoomerfallAmmoTiers, a StaticEventHandler (mods/doomerfall/src/zscript/DoomerfallAmmo.zs), which saves do not keep, and restored actors should not fire WorldThingSpawned again.

**Could break:** After reloading that autosave, a dungeon's ammo would skip tiers and Daggerfall's inventory path.

**Confidence:** Medium (log order observed, the rest from reading code; the load was not tried).

**Confirmed 2026-12-12** (`work/notes/20261212-144646.md`): every map-change autosave into a dungeon is written before the tier roll, and loading it leaves the map's ammo Regular for good. Related, from code only: a Luck ammo drop waiting at the moment of any save (about 1/35 s) is lost. Fix options are in the notes; leaning: roll waiting pickups again after a load.
