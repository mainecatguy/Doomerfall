# Doom armor may not protect Daggerfall HP (AbsorbDamage runs before the HP hit)

Priority: high
Feature: unknown
Closed: 2026-12-14, Not a bug: gamedesign/decisions/20261203-oversight-answers-owner.md (owner: Doom armor is non-functional; remove it). work/backlog/remove-doom-armor.md removes it

Severity: high. Verdict: needs a fix card or owner check (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 24 of the old index, repeats: 0):

[20261126-200147] Doom armor may not protect Daggerfall HP in bridged games: noclass 01's notes say an armor-absorbed hit still reaches Daggerfall HP, because `AbsorbDamage` runs before `DD_BridgeHpHit`. If true, DRLA armor does nothing for the player's real HP. Evidence: `work/notes/20261126-200147.md`. Confidence: medium (the agent's reading, not a measured test).
