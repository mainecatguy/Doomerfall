# Immersive sim in No Guns mode: feasibility research (2026-12-05)

Read-only research. No design decisions. Builds on `20261205-medieval-fantasy-mode-research.md` and `20261204-fantasy-weapon-inventory.md` (not redone).

## 0. Evidence legend

- **[src]** read in the local UZDoom/DFU source this session (verified).
- **[snippet]** from web search result text only. I did not read the page.
- **[inferred]** my reasoning, not checked.
- Web fetch was poor: forum.zdoom.org gave "socket hang up", and PC Gamer pages returned truncated text without the mod names. So nearly all mod facts are **[snippet]**. I downloaded nothing and checked no licenses (assume "ask the author").
- Existing Doomerfall plan: `gamedesign.md` line 28 only says the detection bar exists as a design: monsters forced idle until the bar fills or the player fires; sight facing and sounds fill it faster; Stealth skill slows it. No detection code exists in the repo that I could find (a grep outside worktrees found only the design text).

## 1. Summary table

| Point | Effort | Risk | Easiest path |
|---|---|---|---|
| Stealth (detection bar) | Medium | Medium (tuning and fairness, not tech) | Gate monsters in ZScript; reuse engine senses |
| Hit locations + melee modes | Medium (locations); Medium-high (modes + animation) | Medium | Z-band on a trace plus a facing check; no per-limb hitboxes |
| Few very hard enemies | Medium (AI and animation content); low (tech) | High for content/art, low for tech | Bespoke ZScript monsters with pain and stagger rules |
| Floor traps, hitstun, knockback, kicks | Medium | Medium (monster pathing and map data) | Engine knockback and dropoff already exist; traps are sector specials and Daggerfall-side data |
| Whole immersive-sim layer (all of the above together) | High | High | See section 7 |

## 2. Stealth

### Engine features [src]
- `A_LookEx` / `P_LookForPlayers` take a field of view (`LookExParams.Fov`; `p_enemy.cpp:1251-1287` rejects targets outside fov/2), a sight distance, a hearing distance, and flags to make a monster blind or deaf (`LOF_NOSIGHTCHECK`, `LOF_NOSOUNDCHECK`, per the wiki [snippet]). So a vision cone is native.
- Noise: `P_NoiseAlert` floods sectors with sound (`p_enemy.cpp:108-243`), blocked by sound-block lines (`ML_SOUNDBLOCK`, line 209). Monsters wake on that sound target. Doom's "wake on any noise in connected sectors" is crude (no distance attenuation by default, but `maxdist` is a parameter), so the bar should replace it rather than layer on it.
- `MF_AMBUSH` (line ~1986) makes a monster only wake by sight, not by sound.
- Sight: `P_CheckSight` (`p_sight.cpp:840`) is a line check, no light level. Light-based detection means reading `sector.lightlevel` (and dynamic lights, which are renderer-only) yourself [inferred; sector light is readable from ZScript].

### Existing mods [snippet only]
- Sneaky Doom (ACS, distance-and-stealth-level detection formula, inspired by Splinter Cell and Thief): https://forum.zdoom.org/viewtopic.php?p=769209 and https://forum.zdoom.org/viewtopic.php?p=769237 . Old, ACS.
- A GZDoom light/movement/sound stealth mod with silenced arsenal, crits on unaware enemies, and varied sensory acuity: https://forum.zdoom.org/viewtopic.php?p=1258008 (could not read; name unknown).
- Wolfendoom: Blade of Agony: basic stealth, kill unaware enemies with the knife. Not a bar. Repo says do not reuse without permission: https://github.com/Realm667/WolfenDoom [snippet].
- Blackout (Doom tactical-shooter mod with a stealth and awareness system where gunfire draws monsters) was named in a PC Gamer piece I could not read in full: https://www.pcgamer.com/games/fps/this-mod-transforms-doom-into-a-terrifying-tactical-shooter-and-its-partly-inspired-by-another-pc-gaming-classic/ [snippet; mod name inferred from the search summary].
- ParryMe, Bitter Heretic (backstab damage, quiet weapons unless they hit a wall): https://forum.zdoom.org/viewtopic.php?p=1250697 [snippet].
- Nothing found is a Blood West style per-monster meter. Plan to write it.

### Blood West reference [snippet]
Reviews describe it as proximity plus movement/noise filling a meter per enemy; crouching is quieter; indicators for sight and sound are clear; critics say it can feel like a boring proximity UI. https://www.godisageek.com/reviews/blood-west-review/ , https://www.nme.com/features/blood-west-is-an-intriguing-if-perhaps-overambitious-sandbox-shooter-3168831

### Daggerfall side [src]
- `FormulaHelper.CalculateStealthChance(distance, target)` (`FormulaHelper.cs:285`) is Daggerfall's own Stealth-skill roll. It is a per-roll chance, not a bar. Backstabbing skill exists (line 975) for sneak-attack damage. Doomerfall's pillar already says Daggerfall passes skills to Doom, so the bar's rate multiplier can come from Stealth.

### Assessment
- Effort: **medium**. A per-monster awareness float (0..1) driven by: in-cone line of sight, distance, player speed/crouch, light level, noise events, and Stealth. A ZScript monster base class overrides its `Look` so it only becomes active at 1.0. The bar itself is just a HUD element. The design text in gamedesign.md already specifies the inputs.
- Risks: (a) every monster class needs the override, including the DRLA-style content we import, which hard-codes `A_Look` in its states [inferred]. A global approach (a thinker that forces "idle" by holding `target` null) may be fragile. (b) Doom monsters wake each other (`P_NoiseAlert`, infighting, `A_Alert`-style chains). Needs deliberate handling. (c) Tuning for fairness and for slaughter-sized packs: with a pack, one fill must not wake 40 monsters unless intended. That is a design call. (d) Real-time stealth with an idle pack means the engine's per-tick LookFor cost, only a perf question [inferred].
- Bonus: most of this also serves Guns mode (the same bar), so it is not wasted work.

## 3. Hit locations and melee modes

### Engine reality [src]
- Doom actors are one cylinder (radius, height). There is no per-hitbox damage. `LineAttack`/`LineTrace` return the hit position (`actor.zs:941-942`, `FLineTraceData` has `HitLocation`), so a hit height can be compared with the target's Z and Height. This is the "head band" method used by headshot mods: `headLower = floorZ + height - height*frac` [snippet, https://forum.zdoom.org/viewtopic.php?p=845132 family]. Horizontal side (left/right arm) can be derived from the hit point relative to the target's facing angle [inferred]. So four to seven zones (head, torso, arms L/R, legs) are a few lines of math for hitscan and for melee swings that use LineAttack.
- Projectiles: need the projectile's Z at impact (`MissileActor` hit callback, or `DamageMobj` with inflictor position) [inferred].
- Separate child hitbox actors are the other known method ("Head Boxes and Dead Boxes": https://forum.zdoom.org/viewtopic.php?p=1207796 [snippet]). Known problems from the same results: monsters hit their own hitboxes, limb actors cannot "die" so you fake crippling, kill credit needs DamageMobj on the master. Skip it unless a big or irregular monster needs it [inferred].
- Per-damage-type multipliers exist natively: DamageFactor by type, PainThreshold, PainChance (`actor.zs:271`, `p_interaction.cpp:990`). A location can be passed as a damage type name (head/torso/limb) so the stock factor machinery does the rest [inferred].

### Existing mods [snippet]
- mk-crits (headshots, backstabs, crits; ZScript): thread at https://forum.zdoom.org/viewtopic.php?p=1214075 (unread).
- Nash's ACS headshots (dead): https://forum.zdoom.org/viewtopic.php?p=681144 , https://forum.zdoom.org/viewtopic.php?p=792314
- A limb-system thread for players using separate limb actors: https://forum.zdoom.org/viewtopic.php?p=1145186 (concept/WIP).
- Nothing found that does locational melee with armor per slot.

### Daggerfall side [src]
- DFU already has 7 body parts for armor: `CalculateStruckBodyPart` (`FormulaHelper.cs:866`) picks a random weighted part (head 1/20... e.g. array of 20 entries across parts 0..6), then armor at that slot reduces damage. That is a ready-made rules table. Doom would pass the real struck part instead of a random one. The pillar says Daggerfall owns resistances, so a hit-location input to the existing formula is a natural contract extension [inferred].
- Daggerfall also has swing-direction modifiers (`CalculateSwingModifiers`, `FormulaHelper.cs:~884`): StrikeUp/DownRight/DownLeft change damage and to-hit [src]. These are the closest thing to "melee modes" the rules already hold.

### Melee modes (slash, thrust, overhead)
- Doom weapon states are cheap to branch: each mode is a state sequence chosen by input (attack button plus move direction or a mouse-flick/modifier) [inferred]. Hit shape: slash = wide arc (multiple `LineAttack`s or a `BlockThingsIterator` cone), thrust = long narrow trace with armor-piercing, overhead = short, high damage, hits the head band, slow wind-up. This is within what GZDoom ZScript does for melee [snippet: Hexen-style range-limited traces, https://forum.zdoom.org/viewtopic.php?p=754146].
- No Mount and Blade style directional-input mod found for GZDoom (search result summary). Doom Fighters has light/heavy on Mouse 1/2 only: https://forum.zdoom.org/viewtopic.php?p=1202631 [snippet].
- The hard part is animation art and feel for three to six modes per weapon family (sprites; every mode needs frames), plus a swing needing hit-timing windows per frame. Weapon sprites for fantasy melee are already a content gap (see the earlier notes).
- Directional reading by mouse requires input handling in `PlayerPawn`/event handler (`InputProcess`/`UiProcess` capturing mouse delta) [inferred, not tested].

### Assessment
- Locations: effort **medium** (low for hitscan/melee, medium for projectiles and for a Daggerfall contract change, since Doomerfall is currently built so Doom sends one damage number). Risk **medium**: monster sprites vary in pose and height, so fractional bands misread (crouching, flying, big monsters). The "head low on the model" problem is flagged in results [snippet].
- Modes: effort **medium-high** (mostly sprites and tuning), risk **medium**: the dominant risk is feel, which needs playtests.
- Daggerfall interaction: DFU weapon swing direction modifiers could be reused as the numbers.

## 4. A few very hard enemies instead of crowds

### Engine [src]
- Nothing in the engine limits this. Monster behavior is state-and-function based and fully ZScript-overridable (`A_Chase`, `A_Look`, pain thresholds, `PainChance`, `A_SetPainThreshold`).
- Doomerfall's own encounter placer currently produces slaughter-sized packs. A "few hard enemies" mode is a different encounter table (count down, HP up) plus different AI, which is a design/data change, not an engine change [inferred; I did not read the placer].
- Making a single enemy hard to fight in melee needs: telegraphs (pain/attack states with readable frames), guard/parry states, stamina-like attack recovery, strafing and spacing AI. Stock `A_Chase` is aggressive and straight-line; it does not do spacing by itself. You would write custom chase logic: circling, retreat after attacking, wait-to-strike [inferred].
- Existing material: Legion of Bones skeletons, Herexen, GMOTA monsters, HexArcana, Heretic/Hexen bestiaries (see the earlier note). None are built as duelists [inferred]. ParryMe stuns monsters on parry: https://forum.zdoom.org/viewtopic.php?p=1241118 [snippet].

### Assessment
- Effort: **medium** for tech (AI base class, stagger, guard states), but **high** in content (each hard enemy needs bespoke attack animations and sound). Risk: **high on content and balance**, **low technically**. A single bad duelist AI ruins the mode, so plan for a handful of well-built archetypes, not a bestiary.
- Interaction with Daggerfall: Daggerfall owns spawn/loot and monster stats; Doom owns behavior. The few-hard-enemies mode needs the encounter table (Daggerfall class to Doom actor map) rebuilt for No Guns.

## 5. Floor traps, hitstun, knockback and kicks (Dark Messiah, Arx Fatalis)

### Reference [snippet]
Dark Messiah reviews describe the kick as the core tool: kicking enemies off cliffs, into fire and spike boards, frost making ground slick, knocking supports to crush guards. https://www.pcgamer.com/arkanes-dark-messiah-is-still-the-best-rpg-for-killing-things-with-your-foot (au domain variant in search) , https://www.pcgamer.com/kicking-guards-in-dark-messiah-of-might-and-magic . No dev doc on how it was built was found. It runs on Valve's Source physics [snippet], which Doom does not have.

### Engine features [src]
- Knockback is native and overridable: `P_DamageMobj` pushes the target (`p_interaction.cpp:1317-1330`) via the virtual `ApplyKickback` (callable/overridable from ZScript), skipped by `MF2_NODMGTHRUST`. `Thrust(speed, angle)` is exposed to ZScript (`actor.zs:995`), as is `A_Recoil`. Mass controls how far things fly. So a kick = trace in front of the player plus a large `Thrust` on the target and a forced pain state [inferred, built from verified pieces].
- Hitstun: `PainChance`, `PainThreshold`, `A_Pain`, forced pain via a damage-type pain chance (`p_interaction.cpp:990-1000`). Holding an enemy in a "stagger" state with no control for N tics is ordinary ZScript state work [inferred].
- Ledges: monsters avoid dropoffs. `P_NewChaseDir` steers away when the drop exceeds `MaxDropOffHeight` unless `MF_DROPOFF` is set (`p_enemy.cpp:968-972`). That affects only their own walking. A monster that is thrown (velocity) goes over the edge and falls; the player kick is not blocked by this [inferred from the code path, not run]. Falling damage for monsters exists but is off by default (`LEVEL2_MONSTERFALLINGDAMAGE` / `MF8_FALLDAMAGE`, `p_mobj.cpp:2931`) [src], so a ledge kill needs that flag or a custom landing check.
- Traps: Doom sector specials (damage floors, instant-death floors), scripted `Thing_Damage`/ACS, and sector damage types are stock. Spike boards, fire pits, swinging blades, crushers are ordinary sector actions or small ZScript actors that call `DamageMobj` on anything overlapping [inferred]. Monsters avoid damaging floors partly through pathing, but a thrown one lands in them.
- Knockback into a wall: stock behavior is just to stop. Wall splat or crush needs a custom check on velocity loss [inferred].

### Doomerfall-specific [src]
- `architecture.md:50` shows the project already has custom engine code that changes monster movement on Daggerfall maps (`P_TryMove`, `DD_InGap`). That means the code that handles "is this a Daggerfall map" exists, but also that monster movement rules on Daggerfall maps are non-stock. Any knockback or fall logic must be tested against them [inferred].
- Daggerfall dungeons are corridor-and-room cell geometry with pits and water in places, not purpose-built trap rooms. Daggerfall has no spikes or fire pits as interactive level elements [inferred; not verified]. So "kick into spikes" needs trap props placed by Doomerfall's own encounter or decoration placer, or be limited to what the dungeon blocks already give (lava/water tiles, drops, doors, pits). That is a content and placement task, and it interacts with the pillar that Daggerfall owns the world.
- Dark Messiah style needs deliberate level design for every kill opportunity. Procedural Daggerfall dungeons give far fewer such opportunities than hand-built maps; the design must accept that [inferred].

### Existing mods [snippet]
- Nothing found in the Doom ecosystem that does Dark Messiah style kicking. Project Brutality has a quick-melee key and "fatalities": https://doomwiki.org/wiki/Project_Brutality . Feet on the Ground (Brohnesorge): https://brohnesorge.itch.io/feet-on-the-ground (title suggests kicking/foot play; not read).
- Doom Fighters, GMOTA (hit-stun beat-em-up) have the generic knockback/hitstun pieces. https://combine-kegan.itch.io/gmota (read in the earlier note).

### Assessment
- Effort: **medium**. The kick, knockback tuning, stagger, fall and trap damage are all small ZScript pieces. The weight is in placing hazards and tuning mass/knockback across a whole bestiary.
- Risk: **medium**. (1) Thrown monsters interacting with the project's custom `P_TryMove` squeeze/gap rules. (2) Monster pathing: pack AI that avoids ledges and hazards, so kills come only from being thrown. (3) Doom physics is 2.5D: no tumbling, no ragdolls, stuck-in-wall bugs on knockback into thin lines. (4) Hazards need to exist in generated Daggerfall levels.

## 6. How close have Doom-engine projects gotten?

[snippet unless stated]
- No GZDoom project found that covers the whole list. Nearest pieces: Blade of Agony (melee-first stealth in GZDoom, huge scope, https://github.com/Realm667/WolfenDoom), Blackout (stealth/awareness tactical), Siren (System Shock/Prey/Aliens style, https://www.pcgamesn.com/doom-ii/siren-mod-system-shock-aliens), Doom RPG Mod (RPG stats, https://doomwiki.org/wiki/Doom_RPG_Mod), Diabolus Ex (one Deus Ex style map, https://www.pcgamer.com/doom-2-map-diablolus-ex-takes-deus-ex-human-revolution-to-the-old-school), Hexen (classic melee-and-puzzles, no real stealth).
- Corpus Edax is an immersive first-person melee RPG but standalone, not a Doom mod [snippet from the same PC Gamer search].
- Conclusion [inferred]: the immersive-sim parts are mostly custom work on this engine. Each piece is known to be doable, but each is done by few projects, and none are finished packages.

## 7. What makes it easier or harder

Easier [src]:
- Native sight cone, sight/hearing ranges, sound alert propagation, sound blockers, ambush flag.
- Knockback is a virtual (`ApplyKickback`) and `Thrust` is scriptable; pain and stagger are first-class.
- `LineTrace`/`LineAttack` return the hit point for locational damage.
- ZScript is a full language, so custom AI, HUD bars, and weapon logic are possible. Doomerfall already has ZScript and engine-level changes plus a Daggerfall bridge.

Harder:
- Single-cylinder collision: no limb hitboxes, no ragdolls, no real "hit the arm", no body physics. Locational damage is a fraction of height plus a side from angle, so it is approximate and will read wrong on odd sprites [src/inferred].
- Doom AI is "see, chase, attack"; spacing, guarding, and circling AI have to be written, and the 4 Hexen/Heretic imports will not do it.
- Sprite-based animation: each melee mode, kick, stagger, and hard-enemy attack needs new frames.
- Light-based stealth is not native (sector light must be read manually; dynamic lights are renderer-only) [inferred].
- Procedural Daggerfall levels do not come with hazards or ledges built for kicks.
- Slaughter-sized packs and stealth fight each other: a pack wakes together unless the design says otherwise.

## 8. Biggest obstacles

1. **Content and animation volume** for the melee modes, kick, stagger, and a handful of duelist enemies (sprites, timing, balance). Not an engine problem.
2. **Level fit**: Daggerfall's generated dungeons are not built around hazards or ledges, so the Dark Messiah style kill play has few opportunities unless Doomerfall places hazards itself.
3. **Rules contract**: hit location, melee mode, stealth rate, and stagger all need defined data passed between Doom and Daggerfall (Daggerfall's existing body-part and swing tables are a starting point).

## 9. Rough build order if pursued [inferred, not a decision]

1. Detection bar (it serves both modes).
2. Kick plus stagger plus knockback test in a sandbox map (cheapest way to learn if the feel works).
3. Hit-location bands on melee traces, with the Daggerfall body-part contract.
4. One or two duelist enemy archetypes.
5. Hazard placement.

## Questions for the owner
- Is the immersive sim mode meant to replace the pack-based encounters in No Guns, or sit beside them? That decides whether the encounter placer needs a second table.

## Suspected oversights
None found.

## Sources
- Sneaky Doom: https://forum.zdoom.org/viewtopic.php?p=769209
- Stealth mod thread: https://forum.zdoom.org/viewtopic.php?p=1258008
- Bitter Heretic: https://forum.zdoom.org/viewtopic.php?p=1250697
- ParryMe: https://forum.zdoom.org/viewtopic.php?p=1241118
- Head Boxes and Dead Boxes: https://forum.zdoom.org/viewtopic.php?p=1207796
- ACS headshots (dead): https://forum.zdoom.org/viewtopic.php?p=681144
- mk-crits thread: https://forum.zdoom.org/viewtopic.php?p=1214075
- Limb system thread: https://forum.zdoom.org/viewtopic.php?p=1145186
- Doom Fighters: https://forum.zdoom.org/viewtopic.php?p=1202631
- ZDoom wiki A_LookEx: https://www.zdoom.org/wiki/A_LookEx ; LookExParams: https://zdoom.org/wiki/Structs:LookExParams
- Blood West reviews: https://www.godisageek.com/reviews/blood-west-review/ , https://www.nme.com/features/blood-west-is-an-intriguing-if-perhaps-overambitious-sandbox-shooter-3168831
- Dark Messiah: https://www.pcgamer.com/kicking-guards-in-dark-messiah-of-might-and-magic
- Wolfendoom/Blade of Agony: https://github.com/Realm667/WolfenDoom
- Project Brutality: https://doomwiki.org/wiki/Project_Brutality
- Local source: `UZDoom/src/playsim/p_enemy.cpp`, `p_interaction.cpp`, `p_mobj.cpp`, `p_sight.cpp`; `UZDoom/wadsrc/static/zscript/actors/actor.zs`; `daggerfall-unity-master/Assets/Scripts/Game/Formulas/FormulaHelper.cs`
