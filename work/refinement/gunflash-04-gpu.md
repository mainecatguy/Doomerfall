# Move gun drawing to the graphics card, if it is still too slow

Priority: unknown
Feature: Gun materials and flashes
Order: 4
Summary: only if the worst case is still 20 ms or more: run the per-pixel work on the GPU, on every driver type.

Draft from the flash-layers session, not approved. Part 4 of 4. **Waiting on:** `gunflash-03` measuring 20 ms or more, and the owner on how exact the GPU picture must be (handover note, question 6). **Model:** opus.

## Owner's words (2026-12-13)

- "If remaining performance problems exist, which lets be real they probably will, meaning it takes less than 20 msec to render the worst case,
  we need to parallelize this to the GPU unless the agent believes that parallelizing the computations using GPU (it needs to work generically
  with a general graphics driver btw) isn't going to work at making it this fast."
- "yes, 20ms for everything, the idea is really that we should be able to change ammo and get the gun redrawn accordingly without it in memory
  without stuttering"
- "All this work needs to happen in a way where effectively we're quietly redrawing the gun based on equipped ammo and weapon material in a
  way which quietly intercepts attempts to read data, which is how it currently works in the C++ code."

## What to build

Same branch. First judge whether the GPU can get the worst case under 20 ms, counting the time to send data there. If it can't, stop and write
down why, with numbers. If it can, build it with what every driver offers, not one maker's tools.

**How the 20 ms is measured:** from the moment the gun, its material or its ammo changes until every frame of the gun is ready to draw, with
nothing of that gun in memory. Reading its pictures and sending the result to the graphics card count. The disk cache may be used.

Done when:
- Either the notes show with numbers why the GPU won't get there, or the worst case is under 20 ms in the engine, measured as above.
- In the game, changing ammo or gun causes no visible stutter: the notes give the longest frame while doing it with the worst gun.
- It works with each of UZDoom's renderers (Vulkan, OpenGL and OpenGL ES), and the notes say which were tested on what card.
- The picture matches the CPU version as closely as the owner's answer asks.
- A machine where the GPU version can't run still shows the right picture.
- The game's frame rate while firing is no worse than before.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
