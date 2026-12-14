# Unchecked questions (note taker's inbox)

The note taker appends new design questions from agent reports here (append only; one item per question, with source
run ids, context and options; a repeat question gets its source added to the existing item). The Product Owner filters
this inbox into [`work/questions.md`](questions.md): settled items go to `gamedesign/decisions.md` (or are dropped),
still-open ones get a line in `work/questions.md` and a file in `work/questions/`, and each item is then removed from
here. Keep this file empty apart from new arrivals. Last emptied 2026-12-12 (log: `gamedesign/decisions/20261212-inbox-triage.md`).

- [20261212-233537-r1-bugfixb, 20261212-233537-r2-bugfixb] After a DRLA assembly (for example Pistol into Silenced Pistol), should the assembled gun keep its Daggerfall enchantments, condition (wear), ammo tier and name, as well as its material, or should any of these reset? Agent prefers keeping all. Magic names get the new class (Dwarven Silenced Pistol of Sparks); a hand-typed name stays as typed.
  - Options: keep all (agent preference) or reset some lines; none other given
  - Context: Doom-side enchantment tokens already survive assembly, so keeping them in Daggerfall makes both sides agree. Before the fix the whole assembled gun was lost on the next swap. Card b9.opus.drla-assembly-keeps-material; decisions.md has nothing on assemblies beyond material.
- [20261212-233537-r2-bugfixb] What should an assembled gun weigh and be worth? It keeps the weight and gold value of the gun it was made from, so a Silenced Pistol made from a Pistol sells at a Pistol price. Agent prefers the assembled gun's own table values.
  - Options: keep the source gun's values; use the assembled gun's own WeaponValues.txt values (agent preference)
  - Context: WeaponValues.txt already has weight and value per assembled gun, scaled by material. One-line change: DoomerfallWeaponValues.Apply in DoomerfallDoomItem.Reclass. Card b9.opus.drla-assembly-keeps-material; decisions.md has nothing on assemblies.
- [20261213-000240-r1-bugfixb] Dungeon doors now show their name label from 125 units, but Use opens them only from 64 (town building doors and items: label 125, Use 96). Should dungeon door labels follow Use reach instead?
  - Options: keep 125 for one consistent rule (agent preference), or scale the dungeon door label to Use reach plus 30 percent (about 83)
  - Context: card c1.opus.look-reach-30-percent asked for 125 for all doors; checked dd_look.cpp and door_objects.zs, no recorded design rule for dungeon door reach; no matching decision found in decisions.md
- [20261213-162759-r1-pausesync] Should Daggerfall send its own damage (poison, disease ticks, its spell effects on the player) to Doom and have Doom echo it back, instead of Daggerfall lowering HP itself? Agent leaning: no; a small visual-only pain event could give the pain flash and sound.
  - Options: echo through Doom (needs a flag to skip armor and Willpower, holds damage while paused or loading) or keep as is plus a visual-only event
  - Context: Today Daggerfall lowers HP and Doom copies confirmed HP every tic. Echo would double-apply armor and Willpower unless flagged. Checked dd_bridge.cpp (DD_BridgeHpHit, DD_BridgeHpThink, DD_BridgeWillpowerDamage), DoomerfallHp.cs, DaggerfallEntity.DecreaseHealth. decisions.md has nothing on it.
- [20261213-162759-r2-keybinds] Default keys take V, B, C and M from DRLA, which binds them to remove armor, remove boots, armor special and drop special item. The owner layout gives them to change ammo, spellbook, character and map, so those four DRLA actions have no default key on a fresh install. Does any need a default key?
  - Options: none given (agent leaning: leave unbound, since armor and boots come off via Daggerfall inventory; L stays DRLA PDA)
  - Context: Agent followed the owner key table. Checked decisions.md and the keybinds card.
