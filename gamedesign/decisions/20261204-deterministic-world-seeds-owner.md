# Every persistent world roll is deterministic from fixed inputs

Owner, 2026-12-04.

"A deterministic seed with fixed inputs is the cornerstone we use to uphold our game design pillar that the world is coherent and consistent and has object permanence at least between the same version of the game."

"Rework all seeds to be deterministic based on (location, game time) or to otherwise uphold the specific design pillar ... they don't have to be location game time but they must be that the world has the same drops, encounters, shops, etc., at the same times."

Rule: anything that decides world content the player can come back to (drops, loot, encounters and packs, shop stock, caches) must come out the same for the same place at the same in-game time in the same game version. Real-world time, unseeded random generators and generator state that depends on play history are not allowed for it. Live combat randomness (Doom's moment-to-moment rolls) is not covered.

Clarified the same day: "it's not combat rolls it's about ensuring that things that the external world depends on produce results that to players reinforce a sense that the external world actually exists. For example: If you go to a dungeon, and you see a plasma rifle in that dungeon in a spot, then that's the loot that dungeon has, and if another player goes there they will also find it. We already did loot and it does work this way. Really this needs to be a Daggerfall change if Daggerfall is doing random shit and it may just be this one encounter. But Daggerfall's random shit should be made to be fixed-seed-deterministic."
