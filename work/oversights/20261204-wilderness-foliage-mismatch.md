# Wilderness foliage differs between Daggerfall Unity and Doom

Priority: medium
Feature: unknown
Summary: Verdict: cover and sightlines differ.

What is wrong: [20261203-225857-r2-lightparity] South of Gothway Garden (DDT07154), the two engines show different trees in front of the same camera at all three wilderness spots tried, while the town pairs line up.

Evidence: paired screenshots with sync engaged, D:\dev\DoomDaggerfall-loop\review\lightparity-night\run\wa-sheet.png, wb-sheet.png, wild-sheet.png (player moved 6000-6600 Doom units south with tools/lightparity/night.py --wild --wild-at).

What it could break: the pillar that the world matches Daggerfall's (trees, cover and sightlines differ), and paired visual checks in the wilderness.

Confidence: medium. May be the known "forest past a town map's edge" gap, or a placement or seed mismatch in the wilderness foliage.
