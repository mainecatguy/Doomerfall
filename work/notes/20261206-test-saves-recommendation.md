# Feature-parity test saves: what to cover and how to generate them (2026-12-06)

Research only. Nothing built, no game code changed. Sources: `manual.md` section headings and the Weapon skills, Magic and Weapon materials sections,
`architecture.md` Saves section, and the existing tools named below.

## Recommendation in one paragraph

Write **one Python generator, `tools/test_saves/`**, that starts from a fresh New Game bundle and edits Daggerfall's half (`SaveData.txt`) as JSON:
skills, attributes, gold, inventory, spellbook, position. This is what `tools/magic/crowd_save.py` and `tools/plain_load/run_plain_load.py` already
do, so the technique is proven here. Then add a **"bake" step**: load each edited save once in a paired session and let the game save it. That makes
the final bundle include Doom's snapshot, in today's save format. Doom-side extras (monsters standing nearby) come from a small test pk3 in the style
of `tools/synchronized_save/make_horde.py`, not from save editing. Output goes outside the repo. Nothing is committed.

## 1. What the saves should cover

Seven saves plus a short checklist file for each. The owner's examples (every school, every CC spell with monsters nearby, every weapon, all skills
at 100) are saves 1 to 3. Keep each save to one purpose so a failure points at one feature.

| # | Save | Character and kit | What a human checks |
|---|---|---|---|
| 1 | **Arsenal** | Every skill 100, Strength and Endurance high enough to carry everything, lots of gold. Every Doom gun in the DRLA set, plus ammo of each type. Placed in a dungeon room with the pack from save 3 asleep or absent, or in a safe town yard. | Each gun fires, reloads, uses the right ammo, shows the right skill in Info, correct skill perk behaviour for Shotguns, Automatics, Explosives, Energy, Pistols, Rifles. Two-skill guns (energy pistol, energy shotgun, Plasma Uzi). Melee guns and fists (Hand-to-Hand). Gun enchantments. Weight and hauling. |
| 2 | **Magic schools** | Every skill 100, huge magicka. Spellbook with one standard spell for each of the six schools (Alteration, Destruction, Illusion, Mysticism, Restoration, Thaumaturgy), plus the self-cast spells the manual lists (Levitate, Slowfall, Jumping, Invisibility, Chameleon, Shadow, Light, Free Action, Water Breathing, Water Walking, Shield, Dispel, Identify, Create Item). | Each cast works or is refused with the right message (non-self spells other than CC are refused for now). Skill use counts toward the school. Cost and flash. Each effect's visible result. |
| 3 | **Crowd control** | Same character. Spellbook: Paralyze, Silence, Pacify, Charm, each as a self, a touch and a target version, at low and at max settings (enemies, seconds, radius). Awake monsters placed near: a mixed pack, a pack leader, a boss, a titan, a quest monster. | Nearest N monsters in radius are hit. Leaders and bosses get half the seconds. Titans and quest monsters are immune. No saving throw. Cost scales as designed. Effects end after the seconds. Behaviour after a save and reload mid-effect. |
| 4 | **Materials and tints** | Same gun in every material (Iron to Daedric) and ammo in every tier. Starts after the materials work lands. | Names ("Steel Pistol"), damage by material, ammo tier damage, runtime tint look, weight by material. Info text. |
| 5 | **Town and NPCs** | Mid-level character in a town: gold, a few guns to sell, a locked door, a shop, Mages Guild and Fighters Guild nearby. | Shops (buying, selling Doom guns), Fighters Guild training for the seven weapon skills, spellmaker, door locks and lockpicking, city watch angry-NPC behaviour, townspeople, find NPC, notice board, quest rewards. |
| 6 | **Dungeon and quests** | Mid-level character at a dungeon entrance with an active quest and a pack placed. | Packs, doors in doorways, ambushes, rest interruptions, corpses staying dead, loot drops and pickups reaching Daggerfall's inventory, quest foes. |
| 7 | **Movement and world** | A character at an outdoor spot with water, cliffs, night time on the clock, a horse or cart option. | Swimming, falling and jumping, climbing, transport (foot, horse, cart, ship), light and darkness, torches, weather, fast travel, resting. |

Not saves, so on a plain checklist: New Game and character creation (classes, Doomguy, No Doom class, starting gun), level-up, save and load menus,
death and respawn, the HUD and settings. The first save and the death flow need a human to start from scratch anyway.

Two things to settle with the owner before the cards: the exact list of "every weapon" (derive it from the weapon tables in `tools/weapon_types` and
`tools/weapon_values` so it never goes stale), and whether saves 5 to 7 are wanted at all. The owner only named 1 to 3 and "etc."

## 2. What already exists

- **Edit-a-save precedent.** `tools/magic/crowd_save.py` copies a base save, adds spells to `playerData.playerEntity.spellbook` in `SaveData.txt`, and
  loads it in a paired session. `tools/plain_load/run_plain_load.py` does the same for items: its "gun" case clones an item entry and gives it
  `className=DaggerfallWorkshop.Game.Doomerfall.DoomerfallDoomItem` and a `shortName` of the form `RLShotgunPickup|gun|`. It can also take a Doomerfall
  `.zds` bundle as the source, keep only Daggerfall's files (a "plain save", no Doom half), and load it through the launcher, minimised.
- **Plain loads work.** A save with no Doom half loads and Doom rebuilds the area. `architecture.md` says an unrestorable snapshot falls back to
  a rebuild, so a save without one is a supported case, not a hack.
- **Driving a live game.** `tools/new_game/*` (run_new_game, stage), `tools/quiet_console` (Doom's `-ddqa` channel sends console commands to Doom, and
  screenshots), `tools/synchronized_save/*` (make_horde.py, make_combat.py: test mods that spawn monsters; run_save.py saves and reloads).
  `tools/new_game/stage.py` builds a one-click `play.bat` with the launcher.
- **Test flags.** Many `Doomerfall*Test.cs` components behind command-line flags (`-dfspellbooktest` gives a spellbook with standard spells and full
  magicka, `-dfdevtravel`, `-dfplainloadtest`, and so on). Doom's `equip <class>` QA command gives a gun with full magazine and reserve
  (`UZDoom/src/dd_qa.cpp`).
- **Item catalogue.** `tools/item_gallery` (all Daggerfall items as Doom actors), `tools/doomitems`, `mods/daggerfall_items`.
- Not found: any generator that produces saves by name. `tools/autosaves` is about autosave behaviour only.

## 3. Approaches compared

| | A. Edit the Daggerfall half of a save (JSON) | B. Drive a live paired game to the state, then save | C. Daggerfall console commands from a script |
|---|---|---|---|
| How | Python builds `SaveData.txt` from a base bundle: set skills, items, spells, gold, position. | quiet_run starts the pair, flags and `-ddqa` commands set everything, the game writes the save. | Type or send DFU console commands (add items, set skills). |
| Effort | Small to medium. Precedent in two tools. The work is a data table (which items, which spells). | Medium to large. Window-driven, slow, one failure mode per step (character creation screens, loading waits). | Small to try, but it cannot cover Doom guns or the new CC spells, and DFU's stock commands are limited. Not verified in this repo. |
| When the save format changes | Breaks in plain sight (JSON key missing), fixed in one place. Can drift silently if a new required field appears, which the bake step catches. | Immune: the game writes its own format. | Immune, but only while the commands exist. |
| Daggerfall and Doom stay in sync | Yes if the result is loaded and re-saved by the game ("bake"). Hand-editing both halves is what to avoid. Daggerfall's half only, plain load, is the tested path. | Yes by construction. | Yes, but needs a running pair too. |
| Repeatable and fast | Seconds to build, a minute or two to bake. Deterministic. | Minutes, flaky on timing. | Manual. |
| Needs game launch | Only for the bake and a smoke check. | Always. | Always. |

Doom-side state (monsters near the player, placed pickups) is not in the Daggerfall half. Three ways to get monsters nearby:
(a) put the save at a place where the area's own seeded pack is awake nearby; (b) load a small test pk3 that spawns a chosen pack at `WorldLoaded`,
like `make_horde.py` (preferred, deterministic, behind the test mod only, never in the base game); (c) bake with `-ddqa` spawn commands. Do (b).

## 4. Recommended approach

**A for content, plus a bake pass from B, plus (b) for monsters.** Concretely:

1. A base New Game bundle, made once by the existing new-game driver and kept outside the repo.
2. `tools/test_saves/build.py <name>` reads a small data file per save (skills, attributes, gold, item names, spell recipes, position) and writes
   a plain Daggerfall save folder. Items are written like the "gun" case in run_plain_load.py; spells like crowd_save.py. Gun and spell lists
   come from the existing tables, not hand-typed, so new guns appear in the Arsenal automatically.
3. `bake` loads it in a paired session through quiet_run and the launcher (`--minimized`), loads the monster test pk3 where the save needs one, then has the game
   save, which writes the real bundle with Doom's snapshot. A check reads the bundle back and confirms the skills, items, spells and monster count.
4. A play script per save (like `tools/new_game/stage.py`'s play.bat) that starts the game with the right mods, and a one-page checklist per save in
   `work/notes/` or `manual`-style text.
5. Output goes to `D:\dev\DoomDaggerfall-loop\review\test-saves\` (same place as other review runs). Never in git, since saves hold game-derived data.
   The build can be re-run after any format change, which is the point.

Risks to name: items must match the current item class names (the gallery tables help); skills at 100 need the weapon skills present in the
save's skill array (they are new, so check the array length in the base bundle); position fields for a dungeon entrance need a known-good
sample from a real save; a bake that fails to load is the signal the format moved.

## 5. Cards and sizes

| Card | Size | Notes |
|---|---|---|
| T1. Save builder skeleton: base bundle, JSON edit of skills, attributes, gold, position, check that it loads | Small (about half a day) | Uses run_plain_load.py's bundle reader. Proves one edited save loads with no desync. |
| T2. Bake pass: load in a pair, game saves, read back and verify | Small to medium | Mostly reuse of tools/synchronized_save and plain_load. |
| T3. Save 1 Arsenal (all guns and ammo, skills 100) + checklist | Medium | Needs the gun and ammo list derived from the tables. |
| T4. Save 2 Magic schools + checklist | Small | Spell recipes from `-dfspellbooktest`'s standard-spell logic and crowd_save.py. |
| T5. Save 3 Crowd control with a test-monster pk3 + checklist | Medium | The pk3 follows make_horde.py. Needs the pack placement agreed with the owner. |
| T6. Save 4 Materials and tints | Small | After the materials work (materialtint 02) lands, so the tint list is final. |
| T7. Saves 5 to 7 (town, dungeon and quests, movement) | Medium to large; owner approval first | Position data and quest state are the hard part. Optional. |
| T8. One-click play scripts and a README for the owner | Small | Copy the stage.py pattern. |

Order: T1, T2, T4, T3, T5, T8, then T6. T7 only if the owner wants it. Total for the owner's named saves (1 to 4): roughly 4 to 6 days of agent work.
Costs mostly agent time. Few game launches: the bake only.

## Questions for the owner

- Is "every weapon" every DRLA gun the mod set gives, or only guns that have a Doomerfall mapping? (Looks the same, but the Arsenal's size depends on it.)
- Do you want saves 5 to 7 (town, dungeon, movement) now, or only the four you named?
- For crowd control, should the pack be awake and standing in a ring around you, or asleep in the room?
