# Bullet ammo tiers do nothing on Doom Pistol, Chaingun and Chex Zorchers

Priority: high
Feature: Ammo and ammo tiers
From: queue/ammobullets/done/08.opus.review-black-powder-guns.md
Closed: 2026-12-14, Fixed in 2b6d4124, merged in f6536995 (work/notes/20261214-ammohook.md)

Black Powder, Gemini Rounds and Small Gauge do nothing on Doom's Pistol and Chaingun and Chex's MiniZorcher and RapidZorcher. Evidence: the shot hook saw 0 shots from them (D:/dev/DoomDaggerfall-build/ammotypes08-review/review.txt). Only A_FireBullets and A_FireProjectile call DD_Shot (UZDoom/wadsrc/static/zscript/actors/inventory/stateprovider.zs); A_FirePistol, A_FireCGun and the Chex fire functions do not. Breaks the bullet ammo tiers in standard-WAD play with Daggerfall rules. DoomerfallPowderPause.AddHit probably gives these guns the old tier multiplier instead (not measured). Confidence: high for the missing hook and pause, medium for the damage. Source 20261214-034834-r1-ammobullets.
