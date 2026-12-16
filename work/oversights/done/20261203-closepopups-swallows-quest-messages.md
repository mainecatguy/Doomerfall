# ClosePopups can swallow quest kill messages after a quest foe leader dies

Priority: medium
Feature: unknown
Closed: 2026-12-14, Fixed: commit a1650690 removed ClosePopups, kill popups are shown.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 113 of the old index, repeats: 0):

[20261128-075856-r1-questfoes] DoomerfallMonsters.ClosePopups closes any Daggerfall message box for 4 seconds after a quest foe's leader dies, so with quest foes now counted in buildings and ambushes it can swallow quest kill messages and prompts there too. Evidence: code reading, survey item C5c. Confidence: high.
