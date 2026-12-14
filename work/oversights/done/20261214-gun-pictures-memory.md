# Gun pictures take several hundred MB for one gun

Priority: high
Feature: Gun materials
From: notes/20261214-gun-memory.md
Closed: 2026-12-14, by 02.opus.gun-memory.md in lane guncache

One Widowmaker SMG in one metal with one ammo holds about 560 MB (measured 2026-12-14). Stored sensibly, the same pictures would take about 14 MB (computed). The owner
asked for a report: "This is a red flag that something was majorly done wrong this is like 70 frames are we caching all the different ways the widowmaker could be rendered
all at once because if so that's wrong."

1. **Empty space is stored.** Each firing frame is kept as a full 640x480 picture plus three more full-size working pictures. The gun fills about 1.5% of them.
2. **The gun's little animated screen is treated as muzzle flash.** The Widowmaker has 8 firing pictures. The other 98 are its screen
   (see `20261214-widowmaker-screen-recoloured-by-ammo.md`).
3. **Looks are never freed while the player only changes guns or ammo.** Each metal and ammo used adds about 125 MB for the Widowmaker. The 256 MB limit is only checked
   when a coloured gun on the floor is first drawn (`Evict`, called from `WorldFrame` and not from `DD_TintWeaponSprite`, `UZDoom/src/dd_tint.cpp`).

The second worst gun, the Storm Uzi, holds 128 MB, and 82 MB of that is metal analysis that cropping doesn't shrink. A median gun holds 22 MB. Loaded cache files
count against no limit.

The report recommends storing only the part of each picture with gun in it and enforcing the limit on guns in the hand. Neither should change how a gun looks. (Option A in the notes, colouring the Widowmaker's screen as a screen, would; it is an owner question.) Nothing is built.
This changes what `queue/guncache/01.opus.stays-correct.md` protects, so do this first.

Confidence: high; the causes were checked in the code. Not tested: a session long enough to show that looks are never freed.
