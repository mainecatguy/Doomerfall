# The Widowmaker's little screen is drawn as if it were muzzle flash

Priority: medium
Feature: Gun materials
From: notes/20261214-gun-memory.md
Closed: 2026-12-14, by 02.opus.gun-memory.md in lane guncache

The Widowmaker SMG has a small animated screen (98 pictures, 22x14 pixels). DRLA marks it Bright because it glows, and our gun drawing takes every Bright picture for
a firing frame (`PlanFiring`, `UZDoom/src/dd_tint.cpp`; `firing_pairs` in the Python).

- 20 of the 98 screens, the standard mode's scrolling text, are taken for flame and recoloured by the loaded ammo. Silver turns the text blue; Silver, Moonstone, Ebony
  and Daedric garble it.
- Each screen picture carries a whole resting gun, drawn over the real one. During the spider launch, when the gun moves, the resting gun would cover it.
- It is also most of this gun's memory use (`20261214-gun-pictures-memory.md`).

Other guns have Bright pictures with no flash found in them: Shredder Shotgun (10), High Power Minigun (6), Judge of the Dead (3) and a few more. Nobody has checked whether they are drawn wrong.

Confidence: high on the cause. The garbled text and the covering gun were seen in pictures made with the Python that the game matches, not in the game.
