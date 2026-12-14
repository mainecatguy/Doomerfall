# Black Powder pause can lock Fire for up to 5 seconds after held AltFire

Priority: medium
Feature: Ammo and ammo tiers
From: queue/ammobullets/done/08.opus.review-black-powder-guns.md

Seen on RLWidowmakerSMG. DoomerfallPowderPause.DD_AroundWeapon hides only BT_ATTACK, and the cycle ends only when A_ReFire resets player.refire, which AltFire's refire never shows. Held AltFire runs unpaused, then a 144-tic pause follows that blocks Fire. Confidence: high (logged cycle of 144 tics, no 'pause over' end). Source 20261214-034834-r1-ammobullets.
