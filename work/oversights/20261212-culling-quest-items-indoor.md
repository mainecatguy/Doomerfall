# Indoor quest items may be missed by culling (DoomerfallQuestItems)

Priority: medium
Feature: Dungeon and building loot
Summary: Verdict: unverified.

What is wrong: Daggerfall's CulledGameObjectManager moves objects more than one block from the player. Run 20261212-084900-r1-droppiles found DoomerfallItems.Collect and DoomerfallPiles.Indoor missed such objects (space.GetComponentsInChildren) and fixed both. DoomerfallQuestItems (CollectQuestItems) searches similarly; the agent did not check whether culling moves quest items.

Could break: quest items at far markers not showing in Doom after re-entry or a load.

Confidence: low to medium. Related: oversights/20261203-culled-objects-outdoor-loot.md (outdoor case).
