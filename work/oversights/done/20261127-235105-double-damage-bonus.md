Priority: medium
Feature: unknown
Closed: 2026-12-14, Fixed: DMG_DD_DEALT, commits 4be335a3 and 5bf584bc.

- [20261127-235105] [oversight] Other perks may apply Daggerfall's damage bonus twice. Evidence: the engine applies the bonus to every hit the player deals (UZDoom/src/playsim/p_interaction.cpp:1237, DD_BridgeDamageBonus) unless DMG_DD_DEALT is set, and DMG_NO_ENHANCE does not skip it. In this card the Pistols carry-through got it twice: a -10% character's carry of 88 landed as 79 (fixed here with DMG_DD_DEALT, as burn does). DoomerfallEnergy.zs:139 (energy splash, DMG_THRUSTLESS only) and DoomerfallShotguns.zs:193 (DMG_THRUSTLESS only) deal follow-up damage with the player as source and no DMG_DD_DEALT. If their amounts are worked out from an already-boosted hit, the bonus or penalty compounds. Tests with a random character pass only when its bonus happens to be 0. Confidence: medium. I did not check how those amounts are computed.


---
Triage 2026-12-03: severity medium. Verdict: needs a fix card (Burn and Pistols already fixed; others unverified).
