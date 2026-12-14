# A Luck ammo drop can be lost if the game saves at the same instant

Priority: low
Feature: Ammo and ammo tiers
From: notes/20261214-113148.md

When a monster dies, the extra ammo drop from Luck waits one game tick (1/35 of a second) before it appears. A save made in that tick doesn't keep it, so it never
appears after loading. The same instant can also make a DRLA ammo drop that has already landed give the full amount instead of half.

Where: the `luck*` arrays in `DoomerfallAmmoTiers.WorldThingDied`, `mods/doomerfall/src/zscript/DoomerfallAmmo.zs`. Read from the code, not seen in play.

Confidence: high that it can happen, low impact.
