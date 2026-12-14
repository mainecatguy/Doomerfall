# Move gun drawing to the graphics card, if it is still too slow

Priority: unknown
Feature: Gun materials
Order: 4
Summary: only if the worst case is still 20 ms or more: run the per-pixel work on the GPU, on every driver type.

Draft, not approved. Model: opus. Lane: `gunflash` 04 of 4, on the same branch. **Waiting on:** 03
measuring 20 ms or more. If it doesn't, close this card.

First judge whether the GPU can get the worst case under 20 ms, counting the time to send data there. If it can't, stop and write down
why, with numbers. If it can, build it with what every driver offers, not one maker's tools. Graphics cards round differently, so a
difference of up to 1 in 255 per colour channel from the CPU picture is fine; nobody can see it.

Owner's words (2026-12-13):
- "If remaining performance problems exist, which lets be real they probably will, meaning it takes less than 20 msec to render the
  worst case, we need to parallelize this to the GPU unless the agent believes that parallelizing the computations using GPU (it needs
  to work generically with a general graphics driver btw) isn't going to work at making it this fast."
- "All this work needs to happen in a way where effectively we're quietly redrawing the gun based on equipped ammo and weapon material in
  a way which quietly intercepts attempts to read data, which is how it currently works in the C++ code."

Further clarification (2026-12-13, on what the 20 ms covers): "yes, 20ms for everything, the idea is really that we should be able to
change ammo and get the gun redrawn accordingly without it in memory without stuttering"

So time it from the change of gun, material or ammo until every frame of the gun is ready to draw, with nothing of that gun in memory.
Reading its pictures and sending the result to the graphics card count. The disk cache may be used, since the owner asked for
precalculation.

Done when:
- Either the notes show with numbers why the GPU won't get there, or the worst case is under 20 ms in the engine, changing ammo or gun
  causes no visible stutter (give the longest frame), and the frame rate while firing is no worse than before.
- It works with each of UZDoom's renderers (Vulkan, OpenGL and OpenGL ES), and the notes say which were tested on what card.
- A machine where the GPU version can't run still shows the right picture.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("The `gunflash` parts", with earlier times).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
