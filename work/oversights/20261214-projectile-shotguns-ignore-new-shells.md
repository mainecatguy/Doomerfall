# Projectile shotguns ignore the new shells, so Ebony Sand is far too strong in them

Priority: high
Feature: Ammo and ammo tiers
From: queue/ammotypes/done/02.opus.shells.md

DoomerfallShellPulls.Hold in mods/doomerfall/src/zscript/DoomerfallAmmoShells.zs returns early for DDShot.Projectile shots, so the Marathon Shotguns, Judge of the Dead's missiles and any rail shotgun fire normal projectiles with Steel, Centurion, Fine Buckshot, Adamantium and Ebony shells. The engine hook (A_FireProjectile and DD_Shot in UZDoom/wadsrc/static/zscript/actors/inventory/stateprovider.zs) cannot change a projectile's count. Daggerfall's bonus (for example Ebony +300%) still multiplies ordinary buckshot there with no distance falloff. Confidence high.
