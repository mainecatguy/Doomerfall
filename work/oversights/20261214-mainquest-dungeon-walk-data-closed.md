# Mantellan Crux and Direnni Tower walk data never leaves the quest start area

Priority: medium
Feature: Main quest
From: queue/questbot/done/03.opus.haiku-plays-main-quest-dungeons.md

Mantellan Crux (stage S0000016, save mq16): every route from (906, 838, 792) fails, the search expands the same 4,824 nodes each time. Direnni Tower (S0000502, save mq502): from (916, 1319, 1728) only 94 nodes reachable, no route to the rebel NPC, piles, or exit door at (97, 1101, 961). Woodborne Hall still has the wall at (1306, 935) that the walk data calls open (run 20261214-010210). Likely the dungeon converter's route nodes versus the exact-shape map, or a locked door. Could break automated main quest coverage, and possibly the player's route if the map is really closed. Confidence: medium (graph evidence only). Source 20261214-034839-r2-questbot.
