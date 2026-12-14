# Black Powder makes the Nanomachic Armament Generator fire once and stop

Priority: medium
Feature: Ammo and ammo tiers
From: queue/ammobullets/done/08.opus.review-black-powder-guns.md

RLNanomachicArmamentGenerator with the Firestorm, Sniper or Nano mod, trigger held: 26 shots with Regular Bullets, 1 with Black Powder in 140 tics. Three taps fire 3. The cause was not found; the gun may wait for a state that DoomerfallPowderPause (mods/doomerfall/src/zscript/DoomerfallAmmoBullets.zs) skips. Confidence: high that it happens in the harness, none on the cause. Source: work/notes/20261214-034834.md, odd 11.
