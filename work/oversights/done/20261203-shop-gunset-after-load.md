# Shops may sell no guns after a save load in a fresh session (GunSet)

Priority: medium
Feature: unknown
Closed: 2026-12-13, fixed: oversightfix 01, work/notes/20261212-084905.md
Summary: Verdict: GunSet set only in OnStarter; unverified.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 115 of the old index, repeats: 0):

[20261128-080138-r1-gizmos] DoomerfallShopLots.GunSet, which shops use to decide which guns to stock, is set only from the starter pistol report on a New Game or plain-load arrival, so shops could sell no guns after a save load in a fresh session. Evidence: dd_bridge.cpp NgSendArrived -> DD_ItemsSendStarter, DoomerfallBridge.cs:430, DoomerfallShopLots.cs:409 (read from code, not run). Confidence: medium.
