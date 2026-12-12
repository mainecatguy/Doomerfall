# Magic Test checklist

The Magic Test save is made by `tools/test_saves/magic_test.py` (see its [README](../../tools/test_saves/README.md)). In
Doom's Load Game menu it is named "Magic Test". You are "Magic Tester", in the Gothway Garden Mages Guild, a guild
member, with every spell you can get, all magic skills 100, 300 spell points and 500,000 gold. Eight monsters are awake
and hunting you as soon as the save loads, so be ready to cast. The bake's spell list, with each spell's target, cost and
whether Doomerfall casts it, is in `D:\dev\DoomDaggerfall-loop\review\test-saves\work-magic\run\testsave-magic.txt`.

The monsters (DRLA's): four of a mixed pack (pistol former human, shotgun sergeant, Imp, Demon), a pack leader (Hell
Knight), a boss (Cyberdemon), a titan (Baron of Hell standing in, since the play set has no Black and White titans)
and a quest monster (battle-rifle commando). The roles are stand-ins (see the README): they follow the spell rules of
their role, but the quest monster belongs to no quest. They fight each other too, so cast early.

1. Load it. No message about a damaged or mismatched save; you are inside the guild and the monsters come at you.
2. Character sheet (P): Destruction, Restoration, Illusion, Alteration, Thaumaturgy and Mysticism are 100; Intelligence
   and Willpower 100; spell points 300 of 300; gold 500,000.
3. Spellbook (Backspace): every Mages Guild spell (as the guild's spell shop lists them) and the "Maker ..." spells.
   Spells Doomerfall cannot cast yet (touch and target spells other than Paralyze, Silence, Pacify and Charm) are there
   too: choosing one should be refused with a message and cost nothing.
4. Spells on yourself: cast several from each school (for example Heal, Shield, Levitate, Light, Invisibility,
   Fortify Strength). Each works, costs spell points, and raises its school's skill uses.
5. Spells on enemies: cast Paralyze, Silence, Pacify and Charm (shop and "Maker" versions) at the pack. The nearest
   monsters within the radius are hit; no saving throw. The pack leader and the boss get half the seconds. The titan and
   the quest monster are not affected and do not use up one of the enemies the spell can hit.
6. Recast (X) casts the last spell again.
7. Spellmaker: talk to the guild's spellmaker (one of the guild's NPCs; ask for Make Spell). Make a spell with a crowd
   effect and a self effect; the costs show, gold is taken, and the new spell is in the spellbook and casts.
8. Spell shop: buy a spell from the guild; gold goes down and the spell is added.
9. Save, reload, and check the spellbook and the effects still running.

Anything wrong: note the spell's name (and whether it is a shop or "Maker" spell), what you expected and what happened.
