# Culling fix applies to all culled object types and may have hidden earlier outdoor NPC failures

Priority: medium
Feature: unknown
Summary: Verdict: unverified.

Culling fix in CulledGameObjectManager (found by 04.opus.outdoor-npc-use, run 20261212-124212) applies to every culled object type (static NPCs, billboards, loot, foe spawners, enemies), not only witches. Before it, anything culled before a map-pixel change stayed hidden for good in the hidden world. Other features may have depended on that, or may now start working where they failed. Only the coven talk path was tested. The bug likely exists in plain Daggerfall Unity (CulledGameObjectManager and FloatingOrigin are upstream), so earlier outdoor NPC features (Find NPC on exterior NPCs, quest Persons placed outdoors) were probably hit when entering the NPC map pixel from a neighbour. Not checked. Confidence fix correct: high. Confidence nothing else changes visibly: medium. Earlier outdoor NPC features affected: medium.
