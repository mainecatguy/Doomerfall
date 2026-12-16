# Titan and quest-foe spell immunity may be lost after loading a dungeon save

Priority: medium
Feature: unknown
Closed: 2026-12-14, Owner sent it to least priority on 2026-12-14, with work/least-priority/spells-on-monsters-survive-loading.md
Summary: Verdict: unverified.

dd_spellrank.cpp keeps which placements are titans or quest foes only in memory, filled when the encounter placer runs; not saved. If the placer does not plan again after loading a save inside a dungeon, titans and quest foes lose their crowd-control spell immunity. A comment in dd_monsters.cpp says the army is planned on every visit, which may already cover it. Confidence: low-medium, not investigated. Source 20261212-124604-r1-testsaves.
