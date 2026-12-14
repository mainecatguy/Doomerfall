# Ammotypes lane uses old spawn-parent names

Priority: high
Feature: Gun materials
From: 01.opus.own-system.md
Closed: 2026-12-14, Checked in the merge: the combined build compiles and runs, and the ammo card's code uses none of the old names.

work/queue/ammotypes/01.opus.groundwork.md refers to Actor.DD_SpawnedBy, which the projectiletag branch renames to GetSpawnParentSerial (and DD_SpawnSerial to GetSpawnSerial). If the ammotypes lane wrote ZScript against the old names, the merge will fail to compile. Confidence high that the names differ; unknown whether that lane uses them.
