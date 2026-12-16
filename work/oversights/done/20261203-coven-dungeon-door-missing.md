# Covens seem to have no dungeon door

Priority: unknown
Feature: unknown
Closed: 2026-12-14, Not a bug: commit 777a4022, those places have no entrance in Daggerfall's data.

Source: 20261203-193341 round 1 (card 01.opus.wrong-dungeon-recheck.md).

## What is wrong
Covens seem to have no dungeon door in the exported town. In Daggerfall, covens are enterable dungeons.

## Evidence
Groups 9132 (Tamarilyn Coven) and 155 (Skeffington Coven) list a Coven location in ddruntime.groups.tsv, but the 9132 town export (winter .ddt from the batch25 converter) has only one dungeon door, for The Dunynak Excavation.

## What it could break
Coven entry, and any quests sent to a coven, may be impossible.

## Confidence
Medium. Not checked beyond the 9132 export's door count.
