# Fast-travel enemies-nearby check reads hidden Daggerfall enemies, not live Doom monsters

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 79 of the old index, repeats: 0):

[20261128-025401-r1-restenemies, 20261128-025401-r2-restenemies] The fast travel enemies-nearby check still reads the hidden Daggerfall enemies and foe spawners in a bridged game, never the live Doom monsters, so it could wrongly block or allow fast travel near dead or living packs. Evidence: GameManager.cs AreEnemiesNearby called from DaggerfallUI dfuiOpenTravelMapWindow, and DoomerfallMonsters.OnDeath never destroys the hidden entity. Confidence: medium (read from code, not run).
