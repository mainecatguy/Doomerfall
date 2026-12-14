# Fast travel to an unconverted town can outlast Daggerfall's 30 s arrival wait

Priority: medium
Feature: unknown
Closed: 2026-12-13, fixed: merged in 0d247fc8 (oversightfix 05)
Summary: Verdict: seen at 39 s and 57 s.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 69 of the old index, repeats: 0):

[batch11 merge, 2026-11-28] Fast travel to a town Doom has not converted yet can outlast Daggerfall's 30 s arrival wait (DoomerfallPositionSync.cs, commit 00e80ebc): Doom took 39 s and 57 s in two runs and Daggerfall logged 'Doom did not arrive after fast travel, following Doom's position'. Affects normal K fast travel too. Could break position sync or arrival state after a long first trip. Evidence: review\batch11-stage\verify-logs\st_journal*.txt. Confidence high it happens, effect unknown.
