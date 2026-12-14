# Status effects on mooks

Priority: unknown
Feature: Poison, burn and status boxes
Section: After initial release
Summary: Extend DF status effects to Doom mooks.

**Waiting on:** initial release and owner design.

For initial release, status effects apply only to the player. They need to reach Doom mooks eventually, or they will do almost nothing in slaughter-sized fights. Daggerfall does not track individual mooks, so the likely approach is that Daggerfall defines an effect, such as poison's damage and duration, and Doom runs it on each mook.

The engine bridge and status effect design must leave room for this from the start, so adding it later does not require reworking them.
