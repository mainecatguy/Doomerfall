# Fix the converter causes of dungeon invisible walls in open air

Priority: unknown
Feature: Solid collision that matches Daggerfall
Section: Left over from finished cards
From: 01.opus.invisible-walls-open-air.md

377 of 873 dungeon invisible walls are map differences with four converter causes (46 more map differences, headroom under the box, have no cause yet): A, a face voting over two layouts (177); B, the sliver pass dropping a layer (67); C, the hollow-solid pass removing an open layer (46); D, a Doom sector differing from the converter's face (87, needs a trace first). None is fixed. The tried sliver fix needs its second half and is kept as `tools/dungeon_air/sliver_corners.patch`. 46 headroom, 54 unexplained and 17 blocking-line or 3D-midtex samples are not staged. Notes: work/notes/20261214-091333.md.

Order: do `town-cache-version-key.md` first, or clear the caches. Places already converted on a player's disk are not rebuilt, so this fix would not reach them.
