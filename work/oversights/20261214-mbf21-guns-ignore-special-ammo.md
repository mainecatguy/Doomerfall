# Guns in some custom WADs still ignore special ammo

Priority: low
Feature: Ammo and ammo tiers
From: notes/20261214-ammohook.md

`MBF21_WeaponBulletAttack` in `UZDoom/wadsrc/static/zscript/actors/mbf21.zs` fires its bullets directly and never calls the shot hook
(`DD_Shot`), so guns built with MBF21 DeHackEd in a custom WAD miss the ammo effects. No gun in DOOM.WAD, Chex or DRLA should be affected. Same
fault as the one fixed for Doom's own guns on 2026-12-14 (2b6d4124). Confidence: high for the missing call, from reading only; not tested.
