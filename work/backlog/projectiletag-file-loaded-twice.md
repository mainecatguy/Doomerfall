# ProjectileTag.zs would be defined twice by two mods

Priority: unknown
Feature: Gun materials
Section: Left over from finished cards
From: 01.opus.own-system.md (projectiletag)

Two mods that both include `mods/doomerfall/src/zscript/ProjectileTag.zs` in one load order would define its classes twice, a ZScript error. When the ammo and materials mod (`work/backlog/ammo-and-materials-mod.md`) is made, it should carry the file and Doomerfall should load it rather than its own copy. See `work/notes/20261213-221701-projectiletag.md`, "Notes for later".
