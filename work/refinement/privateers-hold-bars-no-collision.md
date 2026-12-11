# Privateer's Hold cell bars have no collision

**Priority:** low (owner, 2026-12-06). **Model:** sonnet.

## Problem

In Privateer's Hold the player walks straight through the iron bars of the cell (owner's screenshot, 2026-12-06: a wooden
beam over a row of thin dark posts, in a stone room). The bars draw but don't block anything.

Not checked yet: whether this is the converter skipping these bars, a placed model with no collision, or something else.
`work/backlog/collision-improvement-ideas.md` says thin pieces like posts and bars are meant to make their whole cell
solid (`ApplyPosts`), so these bars may be falling outside that rule. I have not read that code.

## Goal

Find out why these bars don't block, and fix it so the player and monsters can't pass through bars like these, in
Privateer's Hold and anywhere else the same cause applies. If the fix is large or changes collision for a lot of other
objects, report the cause and the options instead of building it.

## Done when

- The notes say why the bars had no collision, and how many other places or objects share the cause.
- If fixed: in Privateer's Hold a player can't walk through the bars (checked in a run, with the log or test named),
  and the dungeon still converts and plays as before elsewhere (the existing converter checks pass).
- Play-test list: look at the bars in game and walk into them.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
