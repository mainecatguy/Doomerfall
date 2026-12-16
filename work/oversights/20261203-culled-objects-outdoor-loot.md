# Daggerfall puts away or deletes outdoor people, guards and quest items that are far from the player

Priority: medium
Feature: Two games, one world
Summary: waiting for the owner's input. Outdoor people can stop responding and quest items can end up misplaced. Rewritten 2026-12-14.

**What's happening:** Daggerfall runs hidden behind Doom and keeps its own copy of the area. To save drawing work, it puts away people, item piles, enemies and scenery
more than about 50 meters from the player, and brings them back when the player comes near. This is called culling. Doom draws the world now, so it no longer helps
what the player sees, though it may still save the hidden game some work. Some of what it puts away is the game's only record that a person or guard exists.

**What a player would see** (from reading the code, unless it says a run showed it):

| What happens | How sure |
|---|---|
| Outdoor people stop responding. Entering or leaving any building or dungeon deletes whoever is put away at that moment. Doom still draws them, but Use does nothing until the town is rebuilt. Example: visit a dungeon near a coven, then walk to the coven. | High |
| The city watch forget the player. If the player is more than 50 meters from where the watch were called and steps into a building, the watch are gone when they come out, even if they were right behind them. | High |
| A quest item pile disappears from Doom when the player is more than 50 meters away, and comes back when they return. | Certain, seen in a run |
| A quest item pile moves about 800 meters. Leave it, cross into the next map square, then enter and leave a building, or save and load. | Medium-high |
| A quest item pile near the edge of a map square is missing when the player stands where it should be. | Medium-high |
| Find NPC points to the wrong place for outdoor people after crossing a map square. In a dungeon it says a distant quest person is "not present now". | High |

Not affected: ordinary outdoor monsters, walking townspeople and Doom's own drops.

**Why it keeps coming back:** this cause has been fixed at least three times, once per symptom (outdoor piles, indoor piles, witches). A fourth fix, for quest people in
dungeons, is being made now (`questpeople` 01).

**Ways to stop it** (they can be combined):

| Way | What it fixes | Cost |
|---|---|---|
| Turn culling off when playing with Doom | Everything above | A very small change. The hidden game has more to keep running, mostly in big dungeons; nobody has measured how much slower that is. Distant watch would also count as present, which could turn more town guards hostile. |
| Keep culling, but never delete and keep positions right | The deletions and wrong places | A small change to Daggerfall's code. New features could still forget to look for things that were put away. |
| Our code always looks in one place that includes things put away | Things being missed | Medium. Doesn't stop deletions or wrong places. |
| Give people, guards and piles their own saved records | The underlying weakness | The largest. Touches talking, crime, quests and saves. |

**Question for the owner:** how should the game be protected from this?

**Not checked:** nothing was run. Three runs would settle it: the coven after a dungeon visit, the quest pile across a map square, and the hidden game's speed with culling on
and off in a city and the largest dungeon.

**Evidence** (under `daggerfall-unity-master/Assets/Scripts/`): `Game/CulledGameObjectManager.cs` (distance at 31-33, deletion at 164-170, position at 199-208);
`Utility/FloatingOrigin.cs` 191-197 and `Utility/GameObjectHelper.cs` 740 (piles miss the shift between map squares); `Doomerfall/DoomerfallNpcs.cs` 147-153 and 199;
`DoomerfallGuards.cs` 187-221; `DoomerfallPiles.cs` 185-249; `DoomerfallItemsOutdoor.cs` 52; `DoomerfallFindNpc.cs` 367-432; `Game/PlayerEnterExit.cs` 688, 870, 1190.
