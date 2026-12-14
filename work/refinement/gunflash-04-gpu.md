# Draw the guns on the graphics card

Priority: unknown
Feature: Gun materials
Order: 4
Summary: move the work to the GPU as far as possible, aiming for under 20 ms, and check every pixel against the Python.

Draft, not approved. Model: opus. Lane: `gunflash` 04 of 4, on the same branch, after 03. If 03 already
measures under 20 ms, this card isn't needed.

Move the per-pixel work to the graphics card as far as it can go, using what every driver offers, not one maker's tools. The aim is under
20 ms for the slowest gun: from the change of gun, material or ammo until every frame of the gun is ready to draw, with nothing of
that gun in memory. Reading its pictures and sending data to the card count. The disk cache from part 3 may be used.

**How close to the Python it must be.** Each pixel has four channels (red, green, blue and alpha), each from 0 to 255. Compare the redrawn
gun picture itself, before the game's lighting and scaling, with `gunflash` 01's Python:
- Red, green and blue each within 3 levels, on every pixel.
- On average, each of red, green and blue within half a level over a frame.
- Alpha identical, so the gun and flash keep their exact shape.
- Small differences in Adamantium's lance are fine and don't count against these limits.

Rounding can flip a yes/no choice and change a pixel completely, so work those out ahead of time or in whole numbers. Use full precision
(OpenGL ES allows less), and don't round to 0-255 between steps. The F14 session imitated graphics card rounding on 4 guns: colours moved by at
most 1 level, and only Adamantium's lance on the Stealth Rifle flipped. If a pixel falls outside the limits, find the step that
caused it; don't loosen the limits.

Owner's words (2026-12-13):
- "If remaining performance problems exist, which lets be real they probably will, meaning it takes less than 20 msec to render the
  worst case, we need to parallelize this to the GPU unless the agent believes that parallelizing the computations using GPU (it needs
  to work generically with a general graphics driver btw) isn't going to work at making it this fast."
- "All this work needs to happen in a way where effectively we're quietly redrawing the gun based on equipped ammo and weapon material in
  a way which quietly intercepts attempts to read data, which is how it currently works in the C++ code."
- On what the 20 ms covers: "yes, 20ms for everything, the idea is really that we should be able to change ammo and get the gun redrawn accordingly
  without it in memory without stuttering"

Further clarification (2026-12-13):
- "For part 4 we will want to dispatch the work to the GPU to the extent we can. This is where we hope to get under 20ms. If we cannot that
  is okay but we'll have to evaluate why."
- "Note that later when we move to the graphics card our verification should be that we are accurate to card #1's python script *within the
  limits of rounding during GPU rendering*, this should not be more than a few small units of color, it should be very close but I can't
  give exact numbers off the top of my head here. Please try to define that."
- On the limits above: "Yes I do agree as long as that's compatible with how GPU rounding is"
- "look we don't care about small changes to the adamantium lance"

Done when:
- A test compares every covered gun, firing frame, ammo and material with the Python, and all are within the limits above, apart from small
  differences in Adamantium's lance. The notes give the
  largest and average difference.
- The notes give the worst-case time and the longest frame while changing ammo. If the time is 20 ms or more, they say why, step by step.
- It works with each of UZDoom's renderers (Vulkan, OpenGL and OpenGL ES), the notes say which were tested on what card, and a machine
  where the GPU version can't run still shows the right picture.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("The `gunflash` parts", with earlier times). The reference: `gunflash` 01.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
