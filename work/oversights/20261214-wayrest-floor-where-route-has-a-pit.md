# In Wayrest's castle the map has a floor where the route data has a pit

Priority: high
Feature: Dungeon regression
From: 02.opus.find-and-reach-things.md

Near (-637, 1859) in Wayrest (map DDSHETH7), the test bot's walk data has a pit down to height 96, but Doom's map has solid floor at height 384. The bot stood there twice and could not go down, so the main quest enemy of S0000501 below it was not reached. No door or moving part lies within 40 units. `tools/dungeon_converter/Program.cs` takes its route points from the grid pass and the collision from `RunExactShape`, so the two can disagree. Not checked: which one matches Daggerfall, and whether a player has another way down. Evidence: `work/notes/20261214-010210.md` (on branch `agent/questbotb-20261214-010210` until it is merged). Confidence medium-high.
