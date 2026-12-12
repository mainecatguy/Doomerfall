# Test saves

Generated saves for human feature tests. Nothing generated is committed: the saves hold data derived from game data.

## Gun Test

Every gun Doomerfall supports, in every material, with ammo of every type in every ammo tier, Strength 100, Hauling 100,
100,000 gold and a training dummy close by. Five versions: every gun skill (Pistols, Rifles, Automatics, Shotguns,
Explosives, Energy Weapons, Melee) at 0, 25, 50, 75 and 100.

Regenerate it after any change to the game, the weapon tables or the save format (about an hour, all minimized on a
private desktop):

```
python tools/test_saves/gun_test.py
```

It replaces every `guntest-*.zds` in `D:\dev\DoomDaggerfall-loop\play\run\saves\` and touches nothing else there. The
saves show in Doom's Load Game menu as "Gun Test <skill> - <part>", for example "Gun Test 50 - Shotguns 1 of 2". If
any save fails, the save folder is left as it was. The report, with the folder's file list before and after, is
`D:\dev\DoomDaggerfall-loop\review\test-saves\work\report.txt`; each save's logs are in the folder next to it.

Options: `--game DIR` (the install whose builds and mods make the saves; default `D:\dev\DoomDaggerfall-loop\play`,
which must have `play.bat`, `doomerfall-launcher.exe`, `uzdoom\`, `dfu\` and `data\` as `scripts/play/install.py`
makes them), `--saves DIR` (default `<game>\run\saves`), `--base ZDS`, `--guns-per-part N` (default 30), `--skills`,
`--only SKILL:PART` (one save, for a quick try; nothing is deleted), `--plan` (print the split and stop),
`--probe-inventory` (also time the inventory window).

**Base save.** The generator starts from the Daggerfall half of one Doomerfall save,
`D:\dev\DoomDaggerfall-loop\review\test-saves\base.zds` by default: a New Game save in Privateer's Hold. Any Doomerfall
save will do (its Doom half is not used; its Doom guns and ammo are removed). If it is missing, start a New Game, save,
and copy that `.zds` there.

**How it works.** The gun list is read from `daggerfall-unity-master/Assets/Resources/Doomerfall/WeaponValues.txt`
(the `DRLA` set, without fists, as `DoomerfallWeaponValues.InSet`), and the ammo types and tiers from
`DoomerfallAmmo.cs` and `DoomerfallAmmoTiers.cs`, so new guns and tiers appear by themselves. For each save it writes a
plain Daggerfall save (no Doom half) into a private copy of the game, loads it in a paired session through Daggerfall's
Load window (the supported plain-save path), places the training dummy with Doom's QA channel, and saves with Doom's
console `save` command. The bundle is therefore written by the game itself, in today's format, with both halves. The
same session then loads the finished bundle back as the Load menu does and checks it: the guns Daggerfall holds after
the load, the ammo stacks, the skills, the title, the dummy, and no desync or failure lines. Gun weights and prices
are set by the game on load (`DoomerfallWeaponValues.Apply`). The split is by weapon role (one save per role; roles of
more than 30 guns are cut in even halves; roles of fewer than 8 share one save).

Checklist for the person testing: [`work/notes/20261212-gun-test-checklist.md`](../../work/notes/20261212-gun-test-checklist.md).

## Magic Test

One save, "Magic Test" (`magictest.zds`): you stand in the Gothway Garden Mages Guild (next to Privateer's Hold) as a
Mages Guild member, so its spellmaker and spell shop are a few steps away. The spellbook holds every spell the player can
get in Doomerfall: every spell the Mages Guild sells, and one spellmaker spell ("Maker ...") for every spellmaker effect
Doomerfall can cast (spells on yourself, and Paralyze, Silence, Pacify and Charm at range). All six magic skills are 100,
Intelligence and Willpower 100, the spell point multiplier is 3x Intelligence (300 spell points, full), and you carry
500,000 gold. Eight awake monsters hunt you in the guild hall: a mixed pack of four, a pack leader, a boss, a titan and
a quest monster.

Regenerate it after any change to the game, the spells or the save format (a few minutes, minimized on a private
desktop):

```
python tools/test_saves/magic_test.py
```

It replaces `magictest*.zds` in `D:\dev\DoomDaggerfall-loop\play\run\saves\` and touches nothing else there. If the save
fails, the folder is left as it was. Report: `D:\dev\DoomDaggerfall-loop\review\test-saves\work-magic\report.txt`, logs
in `work-magic\run\` (`testsave-magic.txt` lists every spell with its target, cost and whether Doomerfall casts it).
Options: `--game DIR`, `--saves DIR`, `--base ZDS`, `--work DIR`, as for the Gun Test. The install's Daggerfall build must
include `DoomerfallTestSaveMagic.cs`. Without it the run stops at "the spellbook was not filled" and changes nothing.
After a Daggerfall build, copy the whole `Builds/Windows64` folder, not only `Assembly-CSharp.dll`: Unity lists the
flag-started test components in its data files.

**How it works.** The script writes a plain Daggerfall save from the base save (skills, attributes, spell points, gold)
and bakes it as the Gun Test does, with two test-only additions. Daggerfall runs with `-dftestsavemagic <log>`
(`daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallTestSaveMagic.cs`): once the save has loaded, it fills the
spellbook from the game's own tables (the Mages Guild's buy list, and the spellmaker's effect list filtered by
`DoomerfallMagic.CanCast`), so new spells and newly supported effects appear by themselves, and joins the Mages Guild.
Doom loads the bake mod (`magic_bake.zs`, built into a pk3 in the work folder), which walks the player out of Privateer's
Hold and in through the guild's door (Daggerfall follows, as in play), and places the monsters on the script's signal.
The bake mod is never in the save: its handler is static and the monsters are the mod set's own classes, so the save
loads with the normal `play.bat`. Then Doom saves, loads the bundle back, and the script checks the spellbook against
the logged list, the skills, attributes, magicka, gold, guild membership, that you are inside the guild, the monster
count, and that there are no desync or failure lines. A second session without the bake mod then loads the save, as the
normal `play.bat` would, and checks the map, the eight monsters and the failure lines again. The save is made within a
few tics of placing the monsters, because they are awake and fight each other.

The roles are stand-ins, because only the encounter placer makes real ones (in a converted dungeon). The pack is DRLA's
pistol former human, shotgun sergeant, Imp and Demon. The pack leader is a Hell Knight with Doom's boss flag, so spells on
enemies give it half the seconds, as a leader. The boss is a Cyberdemon (also boss-flagged). The titan would be a Black
and White monster, but the play set does not load those classes, so it is a Baron of Hell. The quest monster is a
battle-rifle commando. The titan and the quest monster both carry
`DoomerfallCrowdTestRank` (immune to spells on enemies, as titans and quest foes are), and the quest monster also the
quest shield. The quest monster belongs to no Daggerfall quest.

Checklist for the person testing: [`work/notes/20261212-magic-test-checklist.md`](../../work/notes/20261212-magic-test-checklist.md).
