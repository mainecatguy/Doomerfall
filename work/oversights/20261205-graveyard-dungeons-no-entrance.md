# 28 graveyard dungeons cannot be entered

Sources: 20261205-004426-r1-bugfix, 20261205-120643-r1-bugfix. Card: 14.opus.coven-doors.md.

**What is wrong:** 28 graveyards (blocks GRVEAS10 and GRVEAS36, for example The Crypts of Wickfield and The Buckingsley Crypts) have a real dungeon but no dungeon door in the converted town map. Full list: `tools/coven_doors/missing_dungeon_doors.tsv`.

**Evidence:** Round 1 found no DDDOORS kind 1 line for them, while every other block passes. The later run reports that Daggerfall's own block data has no entrance, so Daggerfall Unity cannot enter them either. Daggerfall Unity's quest code (`Place.IsDungeonType`) still counts graveyards as dungeons.

**Could break:** A quest that picks a random dungeon can send the player to one they cannot enter, so it cannot be completed. The choice of fix is an owner question in `work/questions-unchecked.md`.

**Confidence:** High that the doors are missing in Doom. The cause is taken from the later run's report.
