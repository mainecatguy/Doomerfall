# A gun dropped on Doom's floor and picked up loses its enchantment value

Priority: medium
Feature: Guns as Daggerfall items
From: notes/20261214-115744.md

 DoomerfallGunCarry.Lines and Apply carry enchantments, condition, ammo tier and name, but not the value. DoomerfallDoomItem.Create then sets the plain price, so the enchantments' share is lost on pickup. Found by reading the code, not tested. Confidence: high.
