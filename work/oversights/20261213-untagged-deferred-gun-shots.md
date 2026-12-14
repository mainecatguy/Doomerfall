# Gun shots outside a weapon action are no longer tagged

Priority: medium
Feature: Gun skill perks
From: queue/projectiletag/done/01.opus.own-system.md

DoomerfallShots.Nearest (distance guess) was removed. ProjectileTagger.Classify in mods/doomerfall/src/zscript/ProjectileTag.zs now tags only shots spawned inside the player's weapon-state action (TagFired). A shot spawned by a deferred script (for example ACS_Execute from a weapon state) gets no gun perks, skill XP or kick credit, and spawns outside a gun's chain (DRLA barrel napalm near a rocket) are no longer credited to the gun. A grep of DRLA and DRLAX ACS found none, but Daggerfall-paired tests and the Rifles, Shotguns, Energy and Pistols tests were not run. tools/attributes/attributes_rework.zs was also changed to call TagFired and its paired test was not run. Confidence no real DRLA gun is affected: medium.
