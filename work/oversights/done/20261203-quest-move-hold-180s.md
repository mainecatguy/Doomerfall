# Stuck quest move keeps both holds 180 s and silently drops saves

Priority: high
Feature: unknown
Closed: 2026-12-14, Fixed: a stuck quest teleport gives up in about 3 seconds, work/notes/20261203-231855.md.

Severity: high. Verdict: needs a fix card (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 221 of the old index, repeats: 1):

[20261203-163829-r1-questsfull] The Daggerfall quest-move hold (DoomerfallQuestStandIns, 180 s) ends only on Doom arrival or timeout because Doom has no event to say it gave up, so a stuck quest move (for example no dungeon door found on the town map) makes saves silently dropped and Doom position ignored for up to 180 s. Evidence: dd_questmove.cpp waits until a deadline, and DoomerfallQuestStandIns.Update releases only on Arrived() or timeout. Confidence: medium (from reading the code, not reproduced).
