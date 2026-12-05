# Vampirism options (research, 2026-12-02)

Owner, 2026-12-02: lycanthropy goes through Walpurgis (Druid werewolf weapon). Vampirism: "I don't know what the fuck we will do." This report lists what Daggerfall's vampirism is, what Doom-side assets exist, and options. Read-only research; nothing was changed.

## Summary

- Most of Daggerfall vampirism is pure rules (infection timer, clan, spells, feeding timer, guild swap, cure quest). It keeps running in Daggerfall with no Doom work.
- Only four parts touch combat or movement: sun damage (can be done as a Daggerfall HP tick), silver-only damage taken, the +20 stats and +30 skills (feed Doom's speed/jump/damage), and "feeding" (a hit on any enemy).
- No local mod has a vampire class or a vampire form. Nothing is called vampire in Walpurgis, Schism, DRLA or DRLAX. There ARE life-drain pieces: Schism's Necro Gauntlets and Life Draining Punch, Walpurgis Myrmidon's Alastor Bardiche lifesteal and its Quad/absorb Icon effect, and DRLAX's chainsaw `lifesteal` parameter.
- Walpurgis lycanthropy is a Druid weapon (slot 2) that plays a transform overlay and is `RestrictedTo DruidPlayer`. Vampirism cannot copy that cleanly because no matching vampire weapon exists. A vampire form would be new art or a reuse of an existing melee set.
- Recommendation: Option 2 (rules plus a small set of Doom effects, with a lifesteal melee weapon borrowed from Schism/Walpurgis as the "fangs"). It is cheap and keeps every Daggerfall mechanic alive. A custom bat or mist form stays in the backlog.

## Daggerfall rules (from Daggerfall Unity code)

Sources: `Game/MagicAndEffects/Effects/Diseases/VampirismInfection.cs`, `Effects/Special/VampirismEffect.cs`, `Effects/Special/PassiveSpecialsEffect.cs`, `Game/Entities/PlayerEntity.cs` (`AssignPlayerVampireSpells`), `Game/Formulas/FormulaHelper.cs`, `Game/Guilds/GuildManager.cs`, `StreamingAssets/Quests/$CUREVAM.txt`. Under `daggerfall-unity-master/Assets/Scripts/` except the quest.

"Doom side?" column: **No** = pure Daggerfall, runs as is. **Small** = Daggerfall pushes a value or event. **Yes** = Doom must do something in combat or movement.

| Part | What Daggerfall does | Doom side? |
|---|---|---|
| Infection | A Vampire or Ancient Vampire enemy that hits the player rolls `specialInfectionChance` and assigns stage-one disease `Vampirism-Infection` (FormulaHelper ~1343). Cannot catch it if already a vampire or werebeast. It is cureable like a normal disease until stage two starts. | Small: Doom must report "a vampire-type monster hit the player" to Daggerfall. Daggerfall's own monster careers are being replaced by Doom monsters, so we need a marker on whichever Doom monsters count as vampires. |
| Stage one (3 days) | Day 1: dream video (ANIM0004). After 3 days: "death" video, game time jumps two weeks to evening, player is teleported to a random small cemetery in the region, vampire spells are assigned, stage two curse starts, popup 401. Region of infection sets the clan. | No (a respawn/teleport into a cemetery area is a normal Daggerfall area load). |
| Clans | Nine clans by region faction: Vraseth, Haarvenu, Thrafey, Lyrezi (default), Montalion, Khulari, Garlythi, Anthotis, Selenu. | No. |
| Stage two (curse) | A permanent racial override. Clones the birth race with immunity to paralysis and disease, plus Sun Damage and Holy Damage flags. | No. |
| Stat and skill bonuses | +20 to all attributes except Intelligence (Anthotis also gets +20 Intelligence). +30 to Jumping, Running, Stealth, Critical Strike, Climbing, Hand-to-Hand. | Small: Daggerfall already pushes speed, jump and damage multipliers to Doom. No new channel needed. |
| Sun damage | 12 HP every 4 game minutes while `IsPlayerInSunlight` (outdoors in daytime). Also blocks fast travel by day. | Small: HP loss is a Daggerfall tick. Doom needs only a visual/sound cue and to carry the HP change. Architecture.md already lists "sunlight damage" as pushed state. |
| Holy damage | 12 HP every 4 game minutes inside temples and Fighter Trainer guildhalls. | Small, same as sun. |
| Silver-only | `MinMetalToHit = Silver`: the player takes damage only from silver or better weapons (and spells). Raises incoming damage checks, as for a werewolf. | Yes, but only if Doom monsters need to know. Doom monsters do not have materials, so this means "most monster attacks do nothing" unless we re-map it. Needs an owner decision (see questions). |
| Feeding | `lastTimeFed` updates on ANY weapon hit on an enemy (`OnWeaponHitEntity`, called from WeaponManager). If the player has not hit anything for more than one day, resting is refused ("not sated"). No HP gain from feeding. | Small: Doom reports "player hit a living enemy" to Daggerfall, which already has the hook for melee. Daggerfall is missing the hook for gun hits. |
| Vampire spells | Levitate, Charm Mortal, Calm Humanoid for all. Clan extras: Vraseth Nimbleness; Khulari Paralysis; Montalion Recall; Thrafey Heal; Garlythi Shield; Selenu Resist Cold/Fire/Shock; Lyrezi Silence + Invisibility; Haarvenu Ice Storm + Wildfire. All cast at minimum cost. Removed on cure. | Depends on the magic mapping (damage magic via Schism, others per `damage-magic-rework`). Levitate, Invisibility and Paralysis touch movement and monster AI. |
| Guilds and factions | Vampires use a separate guild-membership list (`vampMemberships`): normal guilds vanish while vampire, clan guilds appear, and the lists swap back on cure. A vampire clan quest line (P0A01L00 and clan pool) is offered at random. | No. |
| Undead handling | Enemies use their undead attack modifier against a vampire player (FormulaHelper ~1042). | No (rules). |
| Paper doll, head, bark sound | Special vampire head and background images, vampire attack sound. | No, though Doom HUD may want a face. |
| Cure | `$CUREVAM`: 30% chance when a cure is attempted. Hunter's letter, two NPCs (clan contact, Keeper of the Bloodline), a wrong-elder dungeon and the father dungeon. Kill the Ancient Vampire "bloodfather" and the vampirism ends; a hunter's knights are sent after the player (up to 30 spawns, 20% each hour) if the player stalls. | Small: the quest runs in Daggerfall. Its foes are Vampire, Ancient Vampire and Knight, so the Doom monster mapping must provide them. |
| Console | `vamp_feedme`, `vamp_cureme`. | No. |

## Doom assets found

Lycanthropy reference (Walpurgis, `actors/DruidDogMode.txt`, `actors/DruidPlayer.txt`):
- The Druid player is `DruidPlayer`. The werewolf ("Warg Transformation") is a weapon, `DogMode`, slot 2, ammo `Mana1W`. Selecting it plays a transform overlay and a blue screen flash, gives the `DogInHand` token and a vision powerup (`DruidDog1`: grayscale colormap; `DruidDog6`: colour; `DruidDog9`: sepia), and sets speed to 1.25. Deselecting takes them away and reverts speed to 1.15. The claw punches (`A_CustomPunch`, 70-115 damage) and a ground slam are its attacks.
- The weapon has `Inventory.RestrictedTo DruidPlayer`, and the player sprite changes via `DogInHand`. Using it in our player class means lifting that restriction or giving our player the class.
- Walpurgis is therefore a "form = weapon slot" model. Mirror it for vampirism only if a form weapon exists.

Vampire-themed assets:

| Mod | Piece | What it does | Usefulness |
|---|---|---|---|
| Schism | `Weapons/Slot 1/HERETIC_NecroGauntlets.txt` | `Schism_NecroLightning`, damage type `LifeDrain`; on hit gives the shooter `Schism_Health100` (health) repeatedly (up to 30 pulses). | Best fit for "drain life". Needs a clean wrapper (it depends on ACS `Schism_CheckMissileForWarping`). |
| Schism | `Weapons/Slot 1/Melee.txt` `Schism_LifeDrainingPunch` | Melee projectile, 40-45 damage, `LifeDrain` type; on hit gives `Schism_LifeDrainHealth` x10 to the shooter. | Closest to a fang bite or feed. |
| Schism | `BERESERKER_MELEE.txt` (and `_old`) | Drain toggle/token mechanics on a berserk melee. | Possible. |
| Schism | `Items/Artifact.txt` `NightVision`, `NightVisionGiver` (Powerup `Torch`, 4200 ticks) | Infrared-style visor. | Usable for "see in the dark". |
| Schism | `Items/Health2.txt` `Schism_LifeDrainHealth` | The health pickup that drain attacks give. | Part of the drain chain. |
| Walpurgis | `MyrmBardiche.txt` Alastor | "decal and lifesteal" on each swing; Walpurgis README says the Myrmidon Icon gives Quad Damage plus "Absorb HP from Attacks Made". | Lifesteal melee. Restricted to Myrmidon. |
| Walpurgis | `MyrmVorpalAxe.txt` | Thrown axe "leeches life". | Same. |
| Walpurgis | Druid `DogMode` | Night-vision-like powerups (see above). | Template for any form. |
| Walpurgis | `Haemorrage`/`BleedControllerLesser` (blood puffs) | Bleeding on hit, with blood spray. | Flavour only. |
| DRLAX | `Items.zscript` `DoSaw(... lifesteal)` | Chainsaw heals the wielder by `hitdmg * lifesteal` up to 100 HP. | Proves the pattern in the mod we already use for weapons. |
| DRLA Arsenal | `Commando` class (matches only for night-vision or similar flavour), demonic weapons (Hell's Reign, Unmaker, Death's Gaze, Soulstorm Rifle) | Soul and demonic themed, no life drain found. | Not vampires. |
| DRLA Monsters | No vampire monsters. A few mentions are in unrelated comments. | Not vampires. | None |

There is no vampire player class, bat form, mist form or blood-resource system anywhere in these mods. Any true "vampire form" needs new art and ZScript, or reuse of the Druid werewolf with a skin swap (not recommended).

Two repo notes: `work/backlog/lycanthropy-and-vampirism.md` is the owner's open backlog item (design waiting), and `gamedesign.md` row 23 says Daggerfall rules apply and "directly alter movement, vision and survivability in Doom combat". Nothing else in the design mentions vampirism.

## Options (smallest to largest)

### Option 1: Rules only, no Doom changes
Daggerfall runs infection, clans, stat bonuses, the 12 HP sun and holy damage ticks, feeding timer, guild swap, vampire spells and `$CUREVAM`. Doom just sees the existing speed, jump, damage and HP values.
- Gives the player: the full vampire loop and the cure quest. No look change, no bite, no night sight.
- Cost: small. Needs the "vampire monster hit the player" event, the feeding hook for gun hits, and a marker for which Doom monsters count as vampires and ancient vampires. No new art.
- Depends on: HP and stat channel to Doom (exists), the monster-class mapping, and magic mapping for vampire spells (levitate, invisibility, paralysis; a spell with no Doom side simply does nothing).
- Weakness: a vampire plays exactly like a human. Nothing in combat says "I am a vampire".

### Option 2: Rules plus a few Doom effects (recommended)
Option 1, plus:
1. Sun damage with a visible cue: screen burn tint and a smoke or sizzle sound, driven by the Daggerfall tick (Doom only draws the cue).
2. Night vision: a permanent vision powerup while a vampire, modelled on Walpurgis `DruidDog1` or Schism's `NightVisionGiver`.
3. Feeding on kills: a hit on a living enemy sets the satiated flag, and a lifesteal percentage of damage dealt heals the player. Needs one small ZScript hook (like DRLAX `DoSaw`), with the amount and cap decided by Daggerfall. Without it, "feeding" does nothing for HP.
4. A "Fangs" melee weapon: reuse Schism's `Schism_LifeDrainingPunch` or the Alastor swing (health on hit). Lives in the player's melee slot as a bite.
5. Silver-only rule: either skip or map to "most monster attacks cannot hurt you except silver-tagged ones". Skip unless the owner wants it.
- Gives the player: a vampire that feels different (dark vision, drain heals, sun hurts).
- Cost: medium-small. A few days of ZScript and a vampire-state message from Daggerfall to Doom (a flag plus the clan). Sprites reused from Schism or Walpurgis. HUD cue is new but small.
- Depends on: Schism required (like damage magic) or Walpurgis for the weapons, the Daggerfall-to-Doom state channel for status effects (listed in architecture.md), and the weapon-wrapper work.

### Option 3: A full vampire attack set from an existing mod
A vampire-only weapon group (drain claws, a bat swarm or blood projectiles) built from Schism melee and drain pieces, plus Walpurgis-style transform: select the "Vampire form" weapon, play the overlay, gain speed, vision and drain.
- Gives the player: a real fantasy with its own moves, mirroring lycanthropy.
- Cost: large. Needs a decision on who the player is in Doom (a class), new or edited sprites for a vampire arm/overlay, rebalancing against DRLA weapons, and a unified form system shared with lycanthropy. It also affects the Walpurgis plan (the Druid's `RestrictedTo` and `DogInHand` tokens need handling).
- Depends on: option 2, the weapon framework, new art, and owner design on how forms interact with the rest of the loadout.

### Option 4 (not recommended now): Bat or mist form with flight
Daggerfall has no such feature. It would add to the game rather than port Daggerfall. Leave in the backlog.

## Recommendation

Do Option 1 first, as part of the status-effects work (it is mostly there). Then Option 2, in this order: night vision, sun tint and sound, then lifesteal and fangs. Do not start Option 3 until lycanthropy via Walpurgis exists, because the form system should be built once for both.
Keep the fangs on one Schism melee drain, since the owner already requires Schism for damage magic. That avoids a new dependency.
Do not pursue the silver-only rule until the owner decides how Doom monster damage maps to materials.

## Open questions for the owner

1. Which Doom monsters infect (the vampire hit)? Suggest one dark or humanoid monster family (for example Archviles or imps, or only a named vampire set) and a small chance per hit, plus a stronger "Ancient Vampire" for `$CUREVAM`.
2. Should feeding on kills heal the player? Daggerfall's feeding only satisfies a daily timer and gives no HP. Recommended: yes, a small percentage of damage dealt, capped. This is a game-balance call, so it needs the owner.
3. Does sun damage keep Daggerfall's numbers (12 HP per 4 game minutes), given that Doom HP and game time differ?
4. Silver-only: keep, drop, or map to something?
5. Night vision: always on while vampire, or a toggle?
6. Should the vampire have a visible form (like the werewolf), or only the effects above?
7. Is Schism required for vampires (fangs and drain), the same as for damage magic?

## Follow-up (owner, 2026-12-02): rules-only vampirism, infecting hits, and "bright places"

Owner decisions: vampirism is rules only. The player takes vampirism damage in bright places (not only sunlight). Rule effects already reach Doom through the bridge, so they are not Doom work. This section covers the two things that still need Doom to talk to Daggerfall: where an infecting hit comes from, and how "bright" is measured.

### How Daggerfall infects today

`FormulaHelper.OnMonsterHit` (daggerfall-unity-master/Assets/Scripts/Game/Formulas/FormulaHelper.cs ~1266) runs on every monster hit that lands, switching on the attacker's career. `InflictDisease` (~1683) then picks a disease from a list, skips level 1 players, and applies a disease saving throw (the player's resistance). It only affects the player. Special diseases skip the list and use `specialInfectionChance`.

| Daggerfall creature | Rule | Result |
|---|---|---|
| Rat | 5% per hit | Plague, Stomach Rot or Brain Fever (list B) |
| Giant Bat | 2% per hit | list B |
| Zombie | 2% | any of 11 diseases (list C: Plague, Yellow Fever, Stomach Rot, Consumption, Brain Fever, Swamp Rot, Cholera, Leprosy, Red Death, Typhoid, Dementia) |
| Mummy | 5% | list C |
| Vampire, Ancient Vampire | `specialInfectionChance` = 0.6 (a roll of 0-100, so 0.6% per hit); otherwise up to 2% for Plague | Vampirism stage one (`CreateVampirismDisease`, SpecialInfection flag) |
| Werewolf | 0.6% per hit | Werewolf infection |
| Wereboar | 0.6% per hit | Wereboar infection |
| Spider, Giant Scorpion | no disease; the hit casts Paralysis on the player (spell 66) | Paralysis |
| Nymph, Lamia | no disease; fatigue damage (2 per HP of damage for Lamia) | Fatigue |

Fact worth knowing: the 0.6 looks like it was meant as a percent but in Daggerfall Unity it is a 0-100 roll, so it is 0.6%. Keep it unless the owner says otherwise.

### What Doom sends today, and the gap

The bridge's player hit message (`KIND_HP` = `dfb_hp_event`) carries only an event number, hit or heal, and the amount. It does not say who hit. So Daggerfall cannot tell a pinky bite from an imp fireball. The struct has an unused 4-byte `pad` field (offset 12) that could carry a "source category" number without changing the struct size.

Doom monsters are already tagged in `mods/doomerfall/src/doomerfall_encounters.txt` by kind (ZombieMan, Demon, Spectre, LostSoul and so on) with traits (`melee`, `flies`, `stealthy`, `hitscan`, `projectile`), and the dungeon themes already lean VampireHaunt, Crypt and Cemetery toward Spectre, DoomImp, Revenant, Archvile, LostSoul and the RLStealth*/RLNightmareImp classes.

### Proposal: which Doom attacks infect

Rule: only a landed **melee** hit (bite, claw, touch, charge) can infect. Hitscan, projectiles, explosions and splash never infect. This matches Daggerfall, where every infecting creature infects by its own physical attack, and it keeps ranged firefights free of disease rolls.

Each infecting Daggerfall creature gets one stand-in category in the encounter file, as a new rule type (name is a suggestion): `infects <class pattern or kind> <category>`.

| Category (Daggerfall source) | Doom stand-in (melee only) | Why | Disease and chance (Daggerfall's numbers) |
|---|---|---|---|
| Vampire | Spectre kind and RLStealth* classes; Doom Imp claw in the VampireHaunt theme (RLNightmareImp too) | VampireHaunt is already built from these | Vampirism 0.6% (else up to 2% Plague) |
| Ancient Vampire | RLNightmareSpectre; Revenant melee in Crypt and Cemetery themes. These are also the foes for $CUREVAM, so they must be the "bloodfather" stand-ins | Rare, high-level undead | same as Vampire |
| Werewolf, Wereboar | Demon (pinky) bite family; `melee`-only kinds with no `flies` in Mine and NaturalCave themes | Biting beasts. Lycanthropy only counts when the Walpurgis weapon is installed (owner decision), otherwise do not roll | Lycanthropy 0.6% |
| Rat | Lost Soul charge in Cemetery or Crypt themes is the closest "pest bite"; or none | Doom has no rat. Optional | Plague, Stomach Rot or Brain Fever 5% |
| Giant Bat | Lost Soul (flies, melee) | Flying biter | list B, 2% |
| Zombie | Former-human melee in Cemetery or Crypt (RL former classes' melee) | Undead | list C, 2% |
| Mummy | Revenant melee in Crypt themes | Undead | list C, 5% |
| Spider, Scorpion | Arachnotron: its attack is not melee, so skip. Paralysis already has the spell path | Not a disease | skip |

The owner picks the monster-to-creature mapping; this table is a proposal, not a decision. DRLA has many monster classes, so the encounter file's wildcard patterns (`RLNightmare*`, `*Spectre*`) should do the work, with a default of "no infection".

### How the hit reaches Daggerfall

1. Doom side: in the player's damage handler (ZScript), when the damage comes from a melee attack of a monster whose class matches an `infects` rule, send the existing HP event with the category in the spare `pad` field. About ten lines in a new file, plus one line in the main player class, per the AGENTS.md rule on test and hook code.
2. Daggerfall side: a new small class (new file) reads the category, rolls with Daggerfall's chance table above, and calls the same functions Daggerfall already uses: `FormulaHelper.InflictDisease` (keeps the level 1 exemption and the saving throw) for diseases, and `CreateVampirismDisease` or `CreateLycanthropyDisease` with `AssignBundleFlags.SpecialInfection` for the special ones. Daggerfall rolls the dice, since it owns the rules.
3. Rate limit: in Doom, a pack of 30 pinkies bites many times a second, so a per-hit chance would infect the player almost at once. Proposal: Doom sends at most one infection-eligible hit per monster per 2 seconds, and Daggerfall allows at most one disease roll per 5 real seconds in total. This is a balance call for the owner.

### Proposal: measuring "bright place" in Doom

- **Measure:** the light level (0-255) of the sector the player stands in, from UZDoom's `Sector.GetLightLevel()` (it exists in ZScript, `mapdata.zs` line 574), plus dynamic lights near the player. The Doomerfall converter and `dd_lights.cpp` attach user lights to Daggerfall's lamp sprites, so a dynamic light actor within its radius counts. I did not verify that the converter sets exterior sector light from the daylight ambient plus sun values `DoomerfallWorldLook` already sends; that must be checked before relying on it.
- **Daylight:** keep Daggerfall's own `IsPlayerInSunlight` as an extra input (outdoors in daytime counts as bright regardless of the sector number). Daggerfall owns time and weather, and this stays in sync with fast travel and clouds.
- **Rule:** bright means sector light level 192 or more out of 255, or a dynamic light within its radius, or Daggerfall's sunlight. Stock Doom rooms sit at 128-176, so ordinary lit rooms stay safe and fullbright areas, daylight and strong lamps hurt. The threshold is a proposal and is a cvar-level tune.
- **Sampling:** once per game minute (Daggerfall's magic round), or every 35 tics of Doom time if that is easier; send a "bright 0/1" state from Doom to Daggerfall on change.
- **Damage rate:** keep Daggerfall's number: 12 HP per 4 game minutes while bright (`PassiveSpecialsEffect.DamageFromSunlight`). At Daggerfall Unity's default time scale of 12 (`WorldTime.TimeScale`) one game minute is 5 real seconds, so that is 12 HP per 20 real seconds, or 0.6 HP per second. Daggerfall does the damage tick as it does now, and its HP change reaches Doom through the existing bridge. The only change is that "in sunlight" becomes "in sunlight or Doom says bright", a one-condition edit to `PassiveSpecialsEffect` reading the new state.
- **Optional:** scale the damage with how bright it is (for example full rate at 255, half at 192-223). Skip unless the owner wants it.
- **Holy places** (temples and Fighter Trainer halls) are unaffected by this; Daggerfall already tracks them as a place type.

### Open questions for the owner (follow-up)

1. Is the mapping above right (Spectre, Imp claw and Nightmare classes as vampires; pinkies as werebeasts), or should specific monsters be named?
2. Keep Daggerfall's 0.6% for vampire and lycanthropy hits, with a rate limit for packs? Or raise it, since Doom hits are far more frequent and the rate limit already protects against packs?
3. Should ordinary diseases (Plague and the rest) come from Doom monsters at all (rats, bats, zombies, mummies)? Or only vampirism and lycanthropy?
4. Bright threshold 192 of 255, dynamic lights count, damage 12 HP per 4 game minutes (0.6 HP per real second at the default time scale). OK, or lower or higher?
5. Should the damage scale with brightness?
