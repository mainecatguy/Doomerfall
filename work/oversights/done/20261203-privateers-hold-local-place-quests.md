# Privateer's Hold cannot load any quest with a local Place

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 196 of the old index, repeats: 0):

[20261203-135151-r2-outdoorpacks] Privateer's Hold cannot load any quest with a local Place (Daggerfall Unity reports Could not find local site for _house_ with P2=-1, M0C00Y14, P0B10L10 also fails to load), so a player starting there may be unable to get or run town quests; it may only apply to test-started quests whose Place is local random there. Evidence: review\outdoor-persist\dfu\PortableAppdata\Player.log from the 2026-12-03 runs. Confidence: medium.
