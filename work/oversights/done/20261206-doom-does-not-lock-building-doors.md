# Doom does not lock building doors at night

Priority: high
Feature: Opening hours and town gates
Closed: 2026-12-13, fixed: oversightfix 02, work/notes/20261212-093945.md
Summary: Verdict: breaks Daggerfall-owns-locks; unverified.

What is wrong: DoomerfallTransition comment says Doom does not lock building doors yet, so entering one Daggerfall holds locked counts as breaking in. At night the player can walk into closed shops and houses that Daggerfall would keep locked. Daggerfall then switches off everyone inside (DaggerfallInterior.AddPeople).

Evidence: report 20261205-233006-r1-questsfull (lane people-and-items). The lane exempts quest givers only.

Could break: shop NPCs, other residents, shop stock, theft and crime rules, anything relying on closed meaning unreachable.

Confidence: high that the doors are unlocked (stated in code); medium on how much it matters in play.
