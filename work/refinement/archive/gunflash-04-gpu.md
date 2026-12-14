# Draw the guns on the graphics card

Priority: urgent
Feature: Gun materials
Order: 4
Sent back: 2026-12-14, Waits on the owner: is the remaining time acceptable, or should drawing move to the graphics card? All guns match pixel for pixel and the rare wrong frame is fixed. Median 15 ms from disk and 6 ms after an ammo change, but the slowest gun (Widowmaker SMG) takes 89 and 40 ms. Moving its layers to the card and back alone takes 67-71 ms from disk; cutting layers to the gun's box on the CPU is untried. Also: the drawing threads keep about 5 MB each (70 MB at 14 threads). Branch agent/gunflash-20261214-025804, notes work/notes/20261214-025804.md, demo review/gunflash-04b/play.bat. Not merged.
Closed: 2026-12-14, Owner, 2026-12-14: "Merge up gun drawing including the widowmaker, 80ms is going to be good enough." The faster drawing on the processor is merged (29127f9c); no graphics card version is needed.
Summary: move the work to the GPU as far as possible, aiming for under 20 ms, and check every pixel against the Python.

Approved by the owner, 2026-12-13. Model: opus. Lane: `gunflash` 04 of 5, on the same branch, after 03. If 03 already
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
- A test compares every firing frame of `gunflash` 01's 97 guns, in every ammo and material, with the Python, and all are within the limits above, apart from small
  differences in Adamantium's lance. The notes give the
  largest and average difference.
- The notes give the worst-case time and the longest frame while changing ammo. If the time is 20 ms or more, they say why, step by step.
- It works with each of UZDoom's renderers (Vulkan, OpenGL and OpenGL ES), the notes say which were tested on what card, and a machine
  where the GPU version can't run still shows the right picture.

Start from part 3's notes, `work/notes/20261214-012916.md`: the times left (the slowest gun takes 0.4 to 0.5 s from the disk cache), "What takes the
time that is left" and "Left for part 4".

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("The `gunflash` parts", with earlier times). The reference: `gunflash` 01.

## Earlier run

One run (2026-12-14) is already on this branch: read `work/notes/20261214-021633.md`. It made the processor version much faster with many threads
but didn't move anything to the graphics card, and says why. The slowest gun still takes 130 ms from the disk cache and 113 ms on a reload, so
the aim isn't met. What is left, in this order:

- Find and fix the occasional wrong frame: in one of six full comparisons, Judge of the Dead's `JOTDH0` (Silver, Adamantium ammo) was wrong by 3377
  pixels. It came with the threads. Make it happen reliably first, for example with more threads, random delays or many repeats of that
  gun, so you can show it is gone.
- Get the slowest guns under 20 ms. The notes name the steps: work on the gun's own box instead of the whole canvas, and split a
  scoped rifle's big frame across threads. If that can't reach 20 ms, the graphics card is still the owner's wish for what remains: try the
  heaviest per-pixel step there and measure it, or show with a measurement why it wouldn't be faster.
- The times come from one of the fastest machines there is. Also give them with 4 threads, so we know what an ordinary player gets.
