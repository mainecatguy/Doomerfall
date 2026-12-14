# Two other places still take items off without stopping their enchantments

Priority: low
Feature: none
From: notes/20261214-091343.md

Taking armor off by hotkey is fixed (`hotkeyarmor` 01), but the Daggerfall function behind it, `ItemEquipTable.UnequipItem(DaggerfallUnityItem)`, still returns before it stops
the item's enchantments. Two other places call it: `DoomerfallWeaponLoot.ConvertStartingGear` (the starting gear of a new character) and `PlayerEntity.cs` near line 1575. An
enchanted item taken off there would keep its effect. Fixing the function itself would cover every caller.

Confidence: high that the function skips it, low that a player ever meets it.
