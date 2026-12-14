# Dropping and retaking an enchanted gun loses enchantments and fully repairs it

Priority: high
Feature: unknown

Severity: high. Verdict: needs a fix card (CHANGELOG line 43 says owner choice pending).

What is wrong, evidence, what it could break, confidence (original report, line 171 of the old index, repeats: 2):

[20261201-190314-r1-enchantedguns] Critical bug in gunenchantments 01: dropping an enchanted gun and taking it back deletes its enchantments and fully repairs it (DropToDoom sends Doom only the material line and GunState lines; OnTake creates a new item with no legacyMagic and fresh full condition; the held gun drop is affected too). Evidence: DoomerfallDoomItems.cs:491, :403; DoomerfallGunEnchants.cs:103, :208 (found by reading code, not tested in game). Breaks paid enchantments, allows free repair, blocks enchanted-gun-on-the-ground naming. Fix sketch: carry legacyMagic and condition as extra floor tokens like DoomerfallGunMaterial. Confidence: high.
