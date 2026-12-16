Priority: medium
Feature: unknown
Closed: 2026-12-14, Fixed: KeepsTombstone in dd_treadmill.cpp.

- [20261202-231920] [oversight] The world table cannot permanently record that an outdoor or dungeon mook has vanished, because monster ids have bit 63 set, which the treadmill reads as a dynamic id. dd_treadmill.cpp MarkGone erases the row of an id with DYNAMIC_BIT instead of storing a gone marker, and monster ids are tag 5 << 61, so bit 63 is always set. A Daggerfall monster whose corpse is destroyed (rather than parked) therefore loses its table row. Outdoor packs are now protected by Daggerfall's death ledger. Dungeon followers rely on the location record, and that path was not checked. What it could break: a dead follower coming back alive after its corpse disappears. Confidence: medium (the bit layout is certain; whether it actually happens in dungeons is unverified).


---
Triage 2026-12-03: severity medium. Verdict: needs a fix card.
