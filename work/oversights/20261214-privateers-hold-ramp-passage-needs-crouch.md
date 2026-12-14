# Privateer's Hold: standing player cannot pass the passage at the foot of the ramp

Priority: medium
Feature: Dungeons
From: queue/questbotb/done/02.opus.find-and-reach-things.md

In Privateer's Hold a standing player cannot get through the passage at the foot of the ramp near Doom (768, 480); they have to crouch. The gap's sector 205 has a solid 3D floor from 67.5 up. The neighbouring sloped sector 825/737 (floorplane_a 0.2577) rises to 12.8-15 within 16 units, and Doom's player body stands on the highest floor under it, so it rides at z 12.8. 67.5 - 12.8 = 54.7 is less than the player's 56. Measured: a standing move_to stays stuck at (753, 491, 12.8); with +crouch the bot passes to floor 0. Source: converted privateershold.wad TEXTMAP (lines 1372/1815, sectors 205, 825, 826, 827) from tools/dungeon_converter. It could leave a player stuck on the way deeper in, with no hint. Confidence: high that a standing player is blocked; medium on whether Daggerfall meant this passage to need crouching.

Related (medium confidence): the walk graph (tools/dungeon_converter points output, read by tools/qa/nav.py) puts points at y 491 in this 37.5-unit gap (y 461.25-498.75, centre 480) with floor 2 while the player stands at 12.8, so it does not match Doom's player box on slopes; bots or route checks trusting it will be misled.
