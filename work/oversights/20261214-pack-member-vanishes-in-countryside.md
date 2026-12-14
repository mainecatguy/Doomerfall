# A countryside pack's monster can go missing, so the pack never counts as dead

Priority: high
Feature: Outdoor packs
From: notes/20261214-093958.md

Seen once. A two-monster test pack spawned in open countryside (DDOVER01). The player moved away before fighting it, the pack left Doom's window and
was shown again on return. One member (RLFormerHumanPistol) was killed and stayed dead. The other (RLLostSoul, id b0001b7556a5c000) was nowhere in
Doom afterwards: no death line, and neither the test bot nor a list of all monsters found it. Log: `2 spawned`, then `left Doom's window: shown again
at its herd's spot`, then `1 spawned, 1 restored`. Daggerfall still says `came near, living: encounter (ends a rest)` on each return, so the place
could interrupt rest for a fight that isn't there. Not known: whether it flew off, was never spawned the second time, or was lost. Build: questbotb
session, 2026-12-14 02:54. Confidence: high that it was missing in that run, cause unknown. Steps: "Open countryside run" in the note.
