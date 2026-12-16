# Saves holding removed Doomerfall classes fail to load

Priority: medium
Feature: unknown
Closed: 2026-12-14, Settled: old saves are not supported before release, gamedesign/decisions/20261202-no-old-save-compat-owner.md.
Summary: Verdict: unverified for player saves.

Source: 20261209-174109-r1-questsfull through r12, card 02.opus.quest-leaders-and-packs.

**What is wrong:** UZDoom cannot load a save that refers to Doomerfall classes the current pk3s no longer have. The paired quest test save D:\dev\DoomDaggerfall-loop\review\findnpc-stage\run\saves\save18.zds, from 2026-11-27, stops with Unknown object class DoomerfallLightCarbineClip, DoomerfallLightCarbineDrops and DoomerfallItems in savegame, then Failed to restore all objects in savegame, and Doom sits in the menu at tic 0.

**Evidence:** review\questleaders\run\log-q1.txt. None of those classes exists in the current doomerfall.pk3 or doomerfall-drla.pk3.

**What it could break:** every paired quest test that starts inside the Woodwing Residence, meaning tools/quest_foes/quest_foes.py and its wrappers quest_foe_changes, death_masks, monster_gone, bridge_noloss and quest_leaders, run without --town. It may also mean player saves holding removed or renamed items fail to load, which breaks saves.

**Confidence:** high for the test save, medium for player saves.
