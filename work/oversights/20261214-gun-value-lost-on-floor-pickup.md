# A gun dropped on Doom's floor and picked up loses its enchantment value

Priority: medium
Feature: Guns as Daggerfall items
From: 01.opus.value-of-the-new-gun (report 20261214-115744-r1-assembledguns)

 DoomerfallGunCarry.Lines and Apply carry enchantments, condition, ammo tier and name, but not the value. DoomerfallDoomItem.Create then sets the plain price, so the enchantments' share is lost on pickup. Found by reading the code, not tested. Confidence: high.
