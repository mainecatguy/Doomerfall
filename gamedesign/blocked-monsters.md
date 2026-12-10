# Blocked monsters

Monsters that never come from Doomerfall's encounter tables. The definition is the **Blocked monsters** section of
`mods/doomerfall/src/doomerfall_encounters.txt` (`block <class or pattern> <reason>` lines). Keep this file and that
section in step.

## How it works

- The encounter pool is built once per game session. Each class is checked against the block list then, and only then.
  A blocked class never enters the pool, so no army, theme or quest leader can draw it.
- A block list, not an allow list: the pool takes every hostile monster the loaded mods define, so new mods add
  monsters without data work. The things to keep out are a short, named list.
- **Invisible** classes are also remembered by exact class name. A copy can still appear in play without the pool: an
  Arch-vile raising a dead Spectre, a summoner, or a save made before the block. On a Daggerfall map such a monster is
  drawn normally at full alpha (`DoomerfallNoInvisible`, one name lookup per spawned monster). Standard WAD maps are
  left alone.
- Safety net: a class the list does not name but whose defaults make it invisible (Doom's STEALTH flag, render style
  None, or a translucent or additive style below alpha 0.35) is blocked the same way, as `invisible-unlisted`. The
  encounter pool test fails if any class lands there, so the list gets updated.
- The pool also leaves out, by rule rather than by name, classes that are not hostile monsters, are not counted as
  kills (unless an `include` line names them), are replaced by another loaded class, have no loaded art, or fit none of
  Doom's 17 kinds.

## Owner decisions

- **No invisible enemies** (owner, 2026-12-06; `gamedesign/decisions/20261206-no-invisible-enemies-owner.md`): "I just
  think they make the game appear to be buggy and I'm tired of supporting them." Monsters that are invisible or nearly
  invisible never spawn. Partly visible shimmering monsters, such as the Spectre's fuzz, stay until the owner says
  otherwise.
- **Agitating Revenant** (owner, 2026-12-09): DRLA's developer joke actor (5000 HP, splits in two when hurt) must never
  spawn from our tables. Its weapon may still spawn it. The other developer joke actors go with it.
- **One clean definition** (owner, 2026-12-09): "the monsters that are allowed to spawn in the first place should be
  some kind of definition... we can't just do weird shitty string matching that runs over and over, the end result
  should be encounter tables that are cleanly coded and consistent and are integrated in the right place."

## Invisible (27 classes)

"Measured" is the in-game check (`tools/blocked_monsters/verify_invisible.py`, results in
`work/notes/20261209-230913-verify/`): each class spawned alone on a standard map, chasing and attacking a god-mode
player, alpha sampled every 5 tics for 13 s, with a spell out of its sight.

| Class | Mod | Why | Measured |
|---|---|---|---|
| RLStealthZombieman | DRLA | STEALTH flag: unseen until it attacks or is hurt, then fades out again | alpha 0 most of the time (76 of 89 samples below 0.35) |
| RLStealthShotgunguy | DRLA | STEALTH flag | 70/89 below 0.35 |
| RLStealthChaingunguy | DRLA | STEALTH flag (the owner's "invisible sergeants") | 28/89; it fires often, which shows it |
| RLStealthDoomImp | DRLA | STEALTH flag | 68/89 |
| RLStealthDemon | DRLA | STEALTH flag | 82/89 |
| RLStealthCacodemon | DRLA | STEALTH flag | 68/89 |
| RLStealthHellKnight | DRLA | STEALTH flag | 58/89 |
| RLStealthBaronOfHell | DRLA | STEALTH flag | 64/89 |
| RLStealthArachnotron | DRLA | STEALTH flag | 54/89 |
| RLStealthRevenant | DRLA | STEALTH flag | 52/89 |
| RLStealthMancubus | DRLA | STEALTH flag | 57/89 |
| RLStealthArchvile | DRLA | STEALTH flag | 64/89 |
| RLNightmareSpectre | DRLA | additive style, alpha 0; only a faint trail shows | alpha 0 in every sample |
| RLCyberneticSpectre (Mechtre) | DRLA | translucent, alpha 0, fades itself back out while chasing | 80/89 |
| RLNightmareSpectreReborn | DRLA | what a Nightmare Arch-vile raises a dead Spectre into; alpha 0 | alpha 0 in every sample |
| RLCyberneticSpectreReborn | DRLA | what a Cybernetic Arch-vile raises; alpha 0 | 73/89 |
| PurpleSpectre | Colourful Hell | STEALTH flag | 61/89 |
| YellowSpectre | Colourful Hell | STEALTH flag | 63/89 |
| RedSpectre | Colourful Hell | STEALTH flag | 68/89 |
| FireBluSpectre2 | Colourful Hell | STEALTH flag | 82/89 |
| BrownSpectre2 | Colourful Hell | translucent, alpha 0.15 | 0.15 always |
| GraySpectre2 | Colourful Hell | additive, alpha 0.25 | 0.25 always |
| GreenSpectre | Colourful Hell | additive, alpha 0.20 | 0.20 always |
| AbyssDemon2 | Colourful Hell | additive, alpha 0.10 until it attacks | 60/89 |
| AbyssCGuy2 (Abyss Captain) | Colourful Hell | its state code fades it to 0.10 while chasing, until it attacks or is hurt | 7/89, in runs over 1 s |
| AbyssLSoul2 | Colourful Hell | its state code hides it in the floor or ceiling at alpha 0.20 (flattened) and stalks, entered by chance only while no player can see it | never cloaked in the normal run (it teleports next to the player, so it never lost sight); forced into its Hide state it stayed at 0.20 for 7 s. Real, but rare |
| YellowCaco | Colourful Hell | beyond 1000 units its "SeekAndKill" loop roams at alpha 0.1 to 0.3 | 19/89 (while far away) |

The two Reborn Spectres were never pool candidates (they appear only from a raise); they are listed so a raised one is
drawn visible. 25 of the 27 were real pool candidates before the decision: 14 DRLA, 11 Colourful Hell.

Kept, not blocked (shimmer, or the owner has not decided): stock Spectre and RLSpectre (fuzzy, never below 0.35),
Colourful Hell's BlackSpectre2 (translucent 0.45, measured dipping to 0.12 in 21 of 89 samples), DRLA's Nightmare Imp
(fades to 0.10 while no player can see it, back in about 1.5 s once seen).

## Developer joke actors (11 lines, DRLA)

RLAgitatingRevenant, RLDisapprovingRenegade, RLDeveloper, RLYuuka-sama, RLSoloSpaghetti, RLSgtShivers, RLamv2k9,
RLSeryder, RLKyle873, RLRyanCordell, RLMarrub*. From DRLA's `actors/misc/DevelopersDevelopersDevelopersDevelopers.txt`.
Only RLAgitatingRevenant was ever in the pool; RLDisapprovingRenegade is not counted as a kill (never a candidate); the
rest are not hostile monsters with a chase state, so the pool never considered them.

## Other existing reasons

Engineering exclusions made earlier, by reading each mod's actor code. Counts are classes seen with the project load
order (Colourful Hell + DRLA + DRLAX).

| Reason | What | Classes |
|---|---|---|
| end-credits-cast | DRLA's `RLCC*` cast-list actors | 83 |
| DoomRPG-summon | DRLA's `RLDRPG*` summons for DoomRPG | 50 |
| revive-product | `*Reborn`: what a monster turns into when raised | 15 |
| random-variant-selector | DRLA's `RLAdaptive*` (Adaptive difficulty is removed, owner 2026-11-25) | 0 seen |
| debug-class | RLTestVMAbort | 1 |
| summoned-by / phase-of / unused-old-version / nothing-spawns-it | Colourful Hell monsters that appear only as another monster's summon or later phase, and old unused versions; RLSkullOfTheAbyss (DRLA) | 21 |
| not-one-of-the-17-kinds | WolfensteinSS, CommanderKeen, BossBrain, the ID24 (Legacy of Rust) monsters such as the Tyrant | 9 |
| zdoom-extra | ZDoom's `Stealth*` versions of the stock monsters (also invisible) | 12 |
| other-game | the beta Lost Soul and Chex Quest monsters | 7 |

## Totals (project load order)

227 classes are blocked by the list: 27 invisible (16 DRLA, 11 Colourful Hell), 2 developer joke actors seen (DRLA;
11 lines), 198 for other existing reasons (150 DRLA, 20 Colourful Hell, 28 engine). Of these, the two owner decisions
removed 26 monsters that could really spawn before: 25 invisible and the Agitating Revenant.
