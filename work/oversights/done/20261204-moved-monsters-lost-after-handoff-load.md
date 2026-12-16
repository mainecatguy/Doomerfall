# Kept-as-moved monsters that crossed the town-map/overworld handoff can be lost after a load

Priority: unknown
Feature: unknown
Closed: 2026-12-14, Duplicate of 20261204-moved-monsters-lose-kept-after-load, which stays open.

Source: 20261204-192912-r1-bugfix (card 05b.opus.outdoor-packs-redo.md).

What is wrong: dd_treadmill.cpp:701 sets SpawnPoint = Pos at the handoff, and the 'kept live' path in DDTreadmill_ApplyChunk (around line 2861) relies on Park, which then sees an unhurt, non-hunting monster as untouched and drops it.

Evidence: first pureload run of 20261204-192912. Two members stored on leaving DDT07154 (`DDTM left DDT07154: 2 stored as changed`) came back after the load as 'kept live' (`DDLOC ... 2 kept live`), then disappeared after walking away and back.

Could break: persistence of any monster whose only change was being moved across a town/overworld handoff, across a load.

Confidence: medium (seen once; mechanism inferred from code, not traced).
