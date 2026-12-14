# Map-change autosave may leave dungeon ammo untiered

Priority: medium
Feature: Saving and loading
Closed: 2026-12-14, by 01.opus.types-after-loading.md in lane dungeonammo
Summary: NOT fixed. Loading the autosave made on entering a dungeon leaves all its ammo plain. Checked 2026-12-14.

**For the player:** the autosave made on entering a dungeon is written just before the dungeon's ammo gets its types. Loading that save leaves all of that
dungeon's ammo as Regular for good. In the test, all 37 pickups stayed plain.

**Why it wasn't fixed:** nobody tried. The only card (`bugfix` 09b, approved by the owner 2026-12-04) asked for a report and no fix. The report came back on
2026-12-12 with four ways to fix it, the changelog said they wait on the owner, and nobody asked the owner or wrote a card.

**The fix the report leaned toward:** after loading a save, give types to any ammo that's still plain. It's a few lines in our own mod, with no engine change, and
the ammo gets the same types it would have had.

**Related, from reading the code only:** if the game saves in the same instant a lucky ammo drop is about to appear, that drop is lost.

**Evidence:** `work/notes/20261212-144646.md` (shown in play, and the four fixes); `mods/doomerfall/src/zscript/DoomerfallAmmo.zs` (nothing looks for plain ammo after a
load); `tools/autosave_ammo/autosave_ammo.py` repeats it. Confidence high.
