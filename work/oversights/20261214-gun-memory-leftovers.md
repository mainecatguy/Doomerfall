# What the gun memory fix leaves in memory

Priority: medium-high
Feature: Gun materials
From: notes/20261214-115605.md

Memory is limited and no longer grows without end, but four parts of it are not under one limit (`UZDoom/src/dd_tint.cpp`):
- The metal analysis is kept per gun until a separate 256 MB limit (`PrepCap`); the Storm Uzi's is about 90 MB.
- The contents of a gun's two cache files (`flashFiles`, `GunPrep::file`) stay for every gun used in the session: 0.7 MB for the Widowmaker, 6 MB for the Storm Uzi.
- A firing picture still goes to the graphics card as a whole 640x480 texture (about 1.6 MB) when first shown.
- The Shredder Shotgun's first draw is about 7% slower than before (148 to 159 ms, once per gun); its reload is unchanged.

From the code and the run's measurements. Confidence: high.

**After the second run (`work/notes/20261214-134426.md`, merged 2026-12-14), still open:**
- **The graphics card holds much more than the count says.** With all 97 guns in every look drawn, the card held 634 to 826 MB for the whole game, about 500 to 670 MB
  over start-up, though the gun drawing counts 135 to 230 MB. It levels off. Most of it is that each firing picture is still uploaded as a whole 640x480 texture;
  giving the texture only its box is the next step, and needs checking on screen.
- **The drawing threads' working memory is 154 MB of the 384 MB limit** (14 threads, about 11 MB each, freed after 2 s idle). It grows with the number of processor
  cores, and above about 40 threads could pass 500 MB alone.
- **Process memory rose 31 MB from look 4 to look 9 in one of two runs,** while everything counted stayed flat. Cause not found.

**Not tested in the merged fix:** a floor gun staying visible when one frame takes over a second (the fix is in `NowMs` in `dd_tint.cpp`, found by reading);
floor guns up close while looks are being deleted all the time.
