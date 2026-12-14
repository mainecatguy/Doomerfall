# Black Powder pause never applies to RLAutocannon and RLAntiMaterielRifle

Priority: medium
Feature: Ammo and ammo tiers
From: queue/ammobullets/done/08.opus.review-black-powder-guns.md

DoomerfallPowderPause treats a rise in the magazine count (Magazine(), AmmoType1 when the gun has AmmoType2) as a reload, so every shot of these guns ends the pause with '(reload)' at once. Their fire sequences probably move rounds between the two ammo counters. Confidence: medium on the cause, high that there is no pause. Source 20261214-034834-r1-ammobullets.
