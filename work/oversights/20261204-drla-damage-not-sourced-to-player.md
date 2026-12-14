# Some DRLA guns damage monsters without the player as damage source

Priority: medium
Feature: unknown
Summary: Verdict: skill XP and kill credit may be lost.

Sources: 20261204-020211-r1-qabot, r2-qabot, r4-qabot (card 02.opus.god-mode-gun-tester.md).

**What is wrong:** some DRLA guns damage monsters with no hits whose source is the player.

**Evidence:** in the full gun sweep, RLRealityDistortionArray took 1000 HP off its target, RLLaserPulseLauncher 72 and RLHighPowerNuclearBFG9000 200000, each with zero hits sourced to the player (DD_QaDamaged credits only source == player).

**Could break:** if Doomerfall credits kills, skill XP or quest kills by damage source, kills with these guns may not count.

**Confidence:** medium-low. The agent did not check how those systems credit kills.
