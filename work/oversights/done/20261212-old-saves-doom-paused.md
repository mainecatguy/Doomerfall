# Old saves load Daggerfall but Doom holds paused

Priority: medium
Feature: unknown
Closed: 2026-12-14, Settled: old saves are not supported before release, gamedesign/decisions/20261202-no-old-save-compat-owner.md.
Summary: Verdict: unverified.

Source: 20261212-100715-r3-cleanup (and r1/r2 for the ledger error).

What: Every old save tried (builds from 2026-12-01 to about 12-03) loads Daggerfall but then logs 'load 1: Doom could not restore, holding paused', on both pre-removal and post-removal builds. Old saves also fail DoomerfallMonsters.ReadLedger (fsIEnumerableConverter; 'ambushes' is a dictionary, not a list). Not established whether it is only the test harness or a real compatibility break.

Could break: a player with an older save is stuck on a paused Doom.

Confidence: low-medium.
