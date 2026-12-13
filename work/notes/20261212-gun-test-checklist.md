# Gun Test checklist

The Gun Test saves are made by `tools/test_saves/gun_test.py` (see its README). In Doom's Load Game menu they are named
"Gun Test <skill> - <part>". There are 11 parts per skill level (Pistols 1 of 2, Pistols 2 of 2, SMGs, Shotguns 1 of 2,
Shotguns 2 of 2, Rifles, Heavy, Launchers, Energy, Superweapons, Chainsaws and Melee) and five skill levels (0, 25, 50,
75, 100): 55 saves. Each holds its part's guns in all ten materials (Iron to Daedric), 40 ammo stacks (bullets, shells,
rockets and cells in all ten tiers), 100,000 gold, Strength 100 and Hauling 100.

You start in Privateer's Hold. A Baron of Hell stands about 320 units ahead as the training dummy. It is a real monster:
it wakes when it sees or hears you and fights back. The kit weighs more than anyone can carry, so you cannot pick up
more items until you drop some.

For each save:

1. Load it. It should load without a message about a damaged or mismatched save.
2. Open the inventory (I). Weapons & Armor lists the part's guns, each in ten materials ("Steel Pistol", "Daedric
   Pistol"; Iron has the plain name), and the 40 ammo stacks.
3. Pick guns from several materials and put them on hotkeys; equip each.
4. Each gun fires, reloads from the right ammo type, and its damage rises with material.
5. Info (Q, or the inventory's Info) on a gun shows its weapon types, material and weight.
6. Switch a gun's ammo tier: the shot uses the chosen tier, and that tier's stack goes down.
7. Shoot the Baron with a few guns. Compare the same gun at skill 0 and skill 100 (load the other version): hit chance,
   damage and the skill perks should differ as the manual says.
8. Check the character sheet (P): the seven gun skills show the save's level.

Any gun that does not appear, will not equip, or fires the wrong ammo: note its name, material and the save's name.
