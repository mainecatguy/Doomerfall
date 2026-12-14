# Gemini, Small Gauge and Black Powder do little on projectile and rail bullet guns

Priority: medium
Feature: Ammo and ammo tiers
From: queue/ammobullets/done/03.opus.bullets.md

Gemini Rounds, Small Gauge and Black Powder's 340% damage cannot change shots the engine hook does not reach: Anti-Freak Jackal, Hellsing ARMS Casull and Marathon Assault Rifle (projectile bullets), and Gauss Rifle and Anti-Materiel Rifle (rails, no hook). Round 3 added a fallback (DoomerfallPowderPause.AddHit and OldBonus in DoomerfallAmmoBullets.zs) giving these hits the tier's old bonus (+35%, +70%, +100%), a copy of Daggerfall's table kept in two places. Black Powder still halves those guns' firing speed. Tested with a test projectile gun and rail gun, not the DRLA guns. Confidence high.
