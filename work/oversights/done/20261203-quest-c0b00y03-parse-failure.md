# Shipped quest C0B00Y03 fails to parse on its comma dungeon list; other quests may too

Priority: medium
Feature: unknown
Closed: 2026-12-14, Fixed: commit eb283563.

Severity: medium. Verdict: needs a fix card (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 208 of the old index, repeats: 1):

[20261203-150901-r6-questsfull] Shipped quest C0B00Y03 (The Missing Scholar) failed to parse when started in a Gothway Garden residence, so it, and possibly any quest with a comma list of dungeon types, may never be offered. Evidence: Player.log "Parsing quest C0B00Y03 FAILED! Input string was not in a correct format.", next line "Place _mondung_ remote dungeon4,dungeon7"; run w1 in review/quests-full; dungeon-start runs worked only because test code rewrote the line. Confidence: medium (exact parse step not confirmed).
