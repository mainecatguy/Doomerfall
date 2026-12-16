# Loading a save inside a building leaves fade stuck and quest machine stopped

Priority: high
Feature: unknown
Closed: 2026-12-14, Fixed: EndFadeWithoutGui in DoomerfallUi.cs, bugfix 13.

Severity: high. Verdict: needs a fix card (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 112 of the old index, repeats: 1):

[20261128-075856-r1-questfoes, 20261128-075856-r2-questfoes, 20261128-075856-r3-questfoes] Daggerfall's quest machine does not tick while DaggerfallUI.FadeBehaviour.FadeInProgress is true, and the fade stayed stuck true after loading a save inside a building, so quest tasks, timers and `create foe` never ran and quests would stall if this happens in normal play. Evidence: 'fade True' in review\quest-foes\run t4 and t5 Daggerfall logs (paired minimized runs). Confidence: medium (normal windowed launch not checked).
