# Extraction dungeon start counts lever-opened doors as open

Priority: medium
Feature: Dungeons
From: 02.opus.dungeon-start.md

The Extraction Playtest dungeon start only closes doors that start locked. A door that a lever opens (not a lock) counts as open, so the chosen spot could need a lever to walk out. The notes call it rare in Daggerfall dungeons and say it is not handled. Also not modelled: lifts, moving platforms and swimming up. Evidence: work/notes/20261215-171109.md, "Known gaps"; code in mods/doomerfall/src/zscript/DoomerfallExtractionStart.zs. Confidence: medium that it can happen, low that it is common.
