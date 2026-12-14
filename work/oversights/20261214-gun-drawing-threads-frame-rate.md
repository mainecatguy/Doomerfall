# Drawing a gun in the background may dip the frame rate

Priority: medium
Feature: Gun materials
From: refinement/archive/gunflash-04-gpu.md

On the unmerged gun drawing branch, `Start` in `UZDoom/src/dd_tint.cpp` uses every processor thread but two. When a gun on the floor is prepared while the player fights, that could take time from the game for a moment, more so on a processor with few cores. Not measured or play-tested. Confidence medium.
