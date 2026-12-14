# Monster-drop piles vanish across visits (116 in session, 44 after re-entry or load)

Priority: critical
Feature: unknown
Closed: 2026-12-13, fixed: droppiles 01, notes work/notes/20261212-084900.md
Summary: Verdict: breaks total persistence; needs a fix card.

Monster-drop piles vanish across visits (Daggerfall own state). Evidence: in Castle Daggerfall dungeon killing about 300 monsters gave 116 piles in session (16 dungeon plus 100 drops); after leaving and returning or loading, Daggerfall lists only 44 (16 plus 28). Pre-fix batch38 stack does the same (54 to 35). Logs: review\pile-events-fix\run-cd\cd-after3-df.log (changes sent: 100 added, then list 4 changes sent: 28) and run-b38\b38-df.log. Could break: what the player does stays done for loot from big packs, unless a drop cap or expiry is intended. Confidence: medium it is unintended. Source: 20261206-004632.
