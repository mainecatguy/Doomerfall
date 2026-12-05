# Damage magic from Schism's spells: high-level proposal (2026-12-02)

Research only. Nothing was built, run or changed in the game. Schism was unzipped to a scratch folder outside the repo and
read; `SPELLS.STD` was parsed read-only to list the stock spells. Owner decision this answers: damage (Destruction) magic
uses Schism's elemental spells, and without Schism damage magic is deactivated
(`gamedesign/decisions/20261202-schism-walpurgis-magic-owner.md`). Open questions are in `work/backlog/damage-magic-rework.md`.

## Summary

- **Daggerfall side.** Seven families of damage effects, all Destruction. Five elements (Fire, Cold, Poison, Shock, Magic).
  Four delivery types that hit others (touch, single target at range, area at range, area around caster). Spell strength is
  a dice roll that grows with **character level**, not with Destruction skill. Skill only makes the spell cheaper.
- **Schism side.** The spells are on the Sorcerer player class, as weapons: **Piromancy** (fire), **Stormcast** (lightning),
  **Frostmancy** (ice) and **Runecraft** (runes, shields, ultimate spells). Schism has no poison or plain-magic spell weapon
  that I could trace. The monster casters (Skull Wizard, Necromancer, Lich, Wizard) are fire, ice and lightning too.
  Everything is plain DECORATE (no ZScript) and uses Schism's own mana ammo and charge-up casting.
- **Mapping.** Fire, Cold and Shock map cleanly to Piromancy, Frostmancy and Stormcast projectiles. Target-at-range and
  area-at-range map well. Touch and area-around-caster need small additions. Poison and Magic have no clean Schism match.
  Fatigue, Spell Points, Drain and Transfer have no Schism match (and monsters have no fatigue or magicka anyway).
- **Recommendation.** Daggerfall keeps the spell (element, delivery, magicka cost, rolled number). Schism supplies only the
  projectile, explosion, sprites and sounds. Do not use Schism's weapon actors, mana or charge tiers as the rules.
- **Without Schism.** Destruction spells that need a Schism projectile stay in the book but refuse to cast, with a message.
  No magicka is spent. Details and the cases that need an owner ruling are in "Without Schism".

## 1. Daggerfall's damage effects

Code: `daggerfall-unity-master/Assets/Scripts/Game/MagicAndEffects/Effects/Destruction/`. Every effect below has
`MagicSkill = Destruction`, `AllowedTargets = TargetFlags_Other` (touch, single target at range, area around caster, area at
range; never caster-only) and `AllowedElements = ElementFlags_All` unless the table says otherwise. Elements are in
`MagicAndEffectsEnums.cs` (Fire, Cold, Poison, Shock, Magic); deliveries (`TargetTypes`) are in the same file.

| Effect (classic key group,sub) | What it does | Roll or cost inputs | Doom meaning today |
|---|---|---|---|
| Damage Health (4,0) | One hit of HP damage each magic round | Magnitude: base dice + per-level dice | Direct fit. The core damage spell. |
| Damage Fatigue (4,1) | Fatigue damage | Magnitude | Monsters have no fatigue. No meaning. |
| Damage Spell Points (4,2) | Magicka damage | Magnitude | Monsters have no magicka. No meaning. |
| Continuous Damage Health (1,0) | HP damage every round for a duration | Duration and magnitude | Fits as damage over time (burn, poison, freeze-over-time). |
| Continuous Damage Fatigue / Spell Points (1,1 / 1,2) | Same on fatigue or magicka (Sleep, Magicka Leech are built from these) | Duration and magnitude | No meaning on monsters. |
| Disintegrate (5,255) | Chance to wreck armor or kill outright (stock: Sphere of Negation, Hand of Decay) | Chance only | Needs a Doom meaning (instant kill chance? armor strip?). |
| Drain (8 attributes, group 7) | Lowers one attribute until healed | Magnitude | Monsters have no attributes (backlog card: needs a Doom meaning per attribute). |
| Transfer (8 attributes plus Health 11,8 and Fatigue 11,9) | Drain, and the caster gains it. Magic element only. | Magnitude | Transfer Health is life steal. The rest need the same attribute meanings as Drain. |
| Vampiric base (`VampiricFortifyEffect`) | Abstract base for vampire-style fortify effects, not a spell effect | none | Out of scope. |

How strength and cost work (`EntityEffect.GetMagnitude`, `FormulaHelper.CalculateEffectCosts`):

- Magnitude = random(base low..high) + random(plus low..high) x floor(character level / levels-per-step), then the target's
  saving throw and resistances reduce it. **Destruction skill is not in the damage roll.**
- Gold and magicka cost use the skill: `magicka = gold x (110 - skill) / 400`, times 1.0 (touch), 1.5 (target at range), 2.0
  (area around caster) or 2.5 (area at range). A high skill makes spells cheaper, not harder-hitting.
- Stock spells come from `SPELLS.STD` (89 records, loaded by `DaggerfallSpellReader`; mods can add or change them). The ones
  that matter for damage, read from the local file (names are game data and are listed here only to talk about them):

| Stock spell | Element | Delivery | Effect | Roll (base low-high + per-level low-high) |
|---|---|---|---|---|
| Frostbite | Cold | Touch | Damage Health | 1-9 + 1-3 |
| Shock | Shock | Touch | Damage Health | 1-20 + 1-4 |
| Wizard's Fire | Fire | Target | Damage Health | 1-15 + 1-4 |
| Lightning | Shock | Target | Damage Health | 1-25 + 1-5 |
| Ice Bolt | Cold | Target | Damage Health | 1-35 + 1-5 |
| Gods' Fire | Fire | Target | Damage Health | 1-50 + 10-10 |
| Force Bolt | Magic | Target | Damage Health (+ another effect) | 1-30 + 1-10 |
| Fireball | Fire | Area at range | Damage Health | 1-1 + 1-7 |
| Ice Storm | Cold | Area at range | Damage Health | 1-30 + 1-5 |
| Fire Storm | Fire | Area around caster | Damage Health | 1-20 + 1-5 |
| Toxic Cloud | Poison | Area around caster | Damage Health | 1-25 + 1-5 |
| Wizard Rend | Magic | Touch | Damage Spell Points (+ another effect) | 1-14 + 1-1 |
| Wildfire | Fire | Target | Continuous Damage Health | 1-15 + 1-5 (duration about 1 + 3 per level) |
| Spell Drain | Magic | Target | Damage Spell Points | 1-50 + 1-5 |
| Sphere of Negation, Hand of Decay | Magic | Target, Touch | Disintegrate | chance only |
| Vampiric Touch, Energy Leech | Magic | Touch | Transfer Health, Transfer Fatigue | 1-15 + 1-5, 1-10 + 5-5 |
| Strength Leech | Magic | Touch | Drain Strength | 1-9 + 1-1 |

Scale check: Wizard's Fire averages about 8 at level 1 and about 60 at level 20. A DRLA gun hits for tens to hundreds many
times a second, so a stock roll is one to two orders of magnitude too small, as the backlog card says. Doomerfall already
has a precedent for this: gun enchantments (`DoomerfallGunMagic.zs`) roll the spell like Daggerfall does and multiply the
result before applying it as extra damage. Damage magic needs a similar, owner-approved multiplier.

## 2. Schism's spell weapons

Source: `Schism_097D.pk3` (`Actors/Weapons/Slot 2..5/MAGE_*.txt`, `FireProjectiles.txt`, `LightningProjectiles.txt`,
`iceprojectiles.txt`, `UltimateSpells.txt`, `Actors/Player/Sorcerer.txt`). The patch pk3 (0.1) changes only the staff among
these and adds Skull Wizard, Necromancer and Lich as spawn variants of Cacodemon and Pain Elemental; no spell weapon changes.

**Who casts.** Player class `Sorcerer` starts with `MageDagger`, `Frostmancy`, `Piromancy`, `Stormcast`, `Runecraft`, 200
green mana, 200 blue mana and 12 rune ammo. All five carry `ForbiddenTo Schism_Ranger, Schism_Paladin, Schism_Corvus`, so
only the Sorcerer can hold them. They are Brutal-Doom-style weapon actors (`BrutalWeapon`) driven by tokens (quick spell,
reload to make warpers, grenade key for walls).

**Mana and casting model (same for all three elemental weapons).** Max 200 of one mana type (blue for fire, green for
frost and storm; both Schism-owned ammo). Mana refills while the weapon is idle, about 3 per 2 tics, so roughly 50 a second
at 35 tics a second. Holding fire charges a counter and drains mana; the charge level on release picks the spell
(thresholds 25, 50, 75, 100 for fire; frost and storm have more steps). Tapping the quick-spell key picks the default spell.
`AmmoUse` is 0; the code takes mana by hand in each cast state. Cast animations run from about 15 tics for the smallest
spell to 40 or more for the largest.

| Weapon (class) | Element | Spell, by charge or alt-cast | Mana | Delivery | Damage (direct, then splash) |
|---|---|---|---|---|---|
| Piromancy (`Piromancy`) | Fire | Small Fireball | 10 | Projectile, explodes | 30, then 75 radius 100 |
| | | Fireball | held | Projectile, explodes | 60, then 100 radius 200 and lingering 20s |
| | | Big Fireball | held | Projectile, explodes | 150, then 100 radius 200 |
| | | Deadly (homing) Fireball | held | Homing projectile | 100, then 150 radius 250 and lingering |
| | | Purgatory | 200 | Large area blast | `SuperHammerFX` (a very large area effect; not measured) |
| | | Fire Arrow / Fire Bolt / Fire Spear / Onager / Infernal Onager (alt-cast while charged) | 25 / 50 / 75 / 75 / 100 | Fast or heavy projectile | 100 (Bolt), 150 + explosion 100 (Spear), 200 (Onager); others not measured |
| | | Firewalls (grenade key) | 200 | Wall of fire in front | Lingering damage, 0 direct |
| | | Flamethrower (alt-fire) | 10-15 per puff | Short-range stream | 15 + 5 splash per puff |
| Stormcast (`Stormcast`) | Shock (damage type Lightning) | Instant Zap / Quick Zap | 25 | Fast projectile or beam | 50, then 80 and 30s |
| | | Light Lightning, Lightning | 10-25 while charging | Fast projectiles | 80, 50, 30 combined; 200 on the big bolt |
| | | Deadly Lightning, Storm | held | Chain lightning beam plus bolts | Chain lightning 150-450 |
| | | Pulse Ball / Stun Ball / Ball Lightning / Morgenstern (alt-cast) | 25 / 50 / 100 / not read | Slow balls | 45-70 / 40-80 / 15 per tick / 130 |
| Frostmancy (`Frostmancy`) | Cold (damage type Freeze) | Small, normal, Big, Deadly Frostball (ice spikes and spear volleys) | 10 / 10 / 15 / 20 | Fast projectiles | 25-50 each |
| | | Ice Orb, Big Ice Orb | held | Very slow orb | 50, 80 |
| | | Purgatory (blizzard plus ice walls) | 200+ | Area | Mostly 0 direct, freezes |
| | | Freezer balls (alt-cast) | 50 | Projectile | not measured |
| | | Rapid ice shards | 1-5 per shot | Stream | 10-16 each |
| Runecraft (`Runecraft`) | Not elemental | Proximity rune, Shield, Heptagram, warpers (turrets), ultimate spells (Black Hole, Grapes of Wrath, Cloud Kill, Arcane Pulsar in `UltimateSpells.txt`; I did not trace which of these the player can actually cast) | Rune ammo (12) | Mixed | Black Hole uses damage type Disintegrate; Cloud Kill is poison gas |
| Mage Dagger, Mage Staff | Physical | Melee only | none | Melee | not elemental, out of scope |

**Caster monsters (Schism and Heretic ports).** Skull Wizard (400 HP, fans of fire balls), Necromancer (500 HP, fire
projectile plus summons), Lich (1000 HP, ice orb, ice spikes and lightning variants; the patch makes it a Pain Elemental
variant), Heretic Wizard (180 HP, plasma-type ball). Their projectiles reuse the same three elements, with small damage
(Lich ice spike 5-10, Skull Wizard fire projectile 6), so they matter for enemy variety, not for the player's spells.

## 3. Proposed mapping

### Principle

**Daggerfall decides, Schism draws.** The spellbook and spellmaker stay Daggerfall's. A cast produces a request
(element, delivery, rolled damage, magicka cost). Doom spawns the matching Schism projectile and plays Schism's cast sprites
and sounds. The damage is the Daggerfall roll times one owner-set magic multiplier, not Schism's built-in damage numbers.

Three options for the rules layer:

| Option | What it means | Pros | Cons |
|---|---|---|---|
| A. Schism spells as they are | The player casts Schism's weapons with Schism's mana and charge tiers; Daggerfall only reads the result | Least new work; Schism is balanced for Doom-scale damage | Breaks the pillar (Daggerfall owns magicka, spells and the spellmaker). Spellbook and spellmaker would be decoration. |
| **B. Daggerfall rolls, Schism skins (recommended)** | Daggerfall picks element and delivery and rolls damage; Doom spawns the nearest Schism projectile with that damage | Keeps the pillar. Works with every spellmaker spell. Reuses Schism art, sound, explosions. | Needs a multiplier decision and a few new Doom-side pieces (touch, caster-area). |
| C. Hybrid with charge tiers | As B, but holding fire raises cast tier (small to big) like Schism, scaling damage and cost | Keeps Schism's feel and a reason to hold | More rules. Tier would need a Daggerfall meaning (spell level? skill?). Can be added later on top of B. |

### Element mapping

| Daggerfall element | Doomerfall damage type | Schism source | Notes |
|---|---|---|---|
| Fire | Thermal | Piromancy projectiles (fireball family, fire bolt, wall) | Clean. Thermal burn look already exists in Doomerfall. |
| Cold | Frost on monsters (owner: nothing deals Frost to the player) | Frostmancy (ice spike, orb, blizzard) | Clean. Schism uses damage type Freeze and freezing monsters; Doomerfall needs to decide what Freeze does to DRLA monsters (backlog "generic freezing"). |
| Shock | Shock | Stormcast (lightning bolts, chain lightning, pulse ball) | Clean. Schism type Lightning maps to Shock. |
| Poison | Poison | No Sorcerer spell weapon found. Cloud Kill gas (`UltimateSpells.txt`) and Schism's poison monster gas clouds are the only poison visuals. | **Does not map cleanly.** Needs an owner or art decision. |
| Magic | Magic | No elemental Schism spell. Candidates: Arcane Pulsar (`UltimateSpells.txt`), a purple Stormcast or Frostmancy re-skin, Black Hole. | **Does not map cleanly.** |

### Delivery mapping

| Daggerfall delivery | Schism equivalent | Fit |
|---|---|---|
| Single target at range | Small/normal fireball, ice spike, quick zap | Good. Pick by element. |
| Area at range | Fireball, Big Fireball, Ice Orb, Ball Lightning, Pulse Ball | Good. The explosion radius is Daggerfall's area radius, not Schism's. |
| Touch | Nothing. Schism's dagger is melee but not a spell | Needs a very short range version of the same projectile (spawn on contact, range about a melee swing). Easy but new. |
| Area around caster | Nothing exact. Frost Purgatory (blizzard) and fire Purgatory are far bigger and cost 200 mana | Needs a player-centered explosion with the element's impact art. New but small. |
| Caster only | n/a (not a damage delivery) | none |

### Effect mapping

| Daggerfall effect | Proposed Doom result |
|---|---|
| Damage Health | The projectile or explosion above. The main case. |
| Continuous Damage Health | Same projectile; on hit applies a damage-over-time status (burn for Fire already exists; poison and freeze need Doom-side status). |
| Disintegrate | No Schism fit. Black Hole (damage type Desintegrate) is the only candidate; probably better left to the owner (instant kill chance? armor strip?). |
| Damage Fatigue, Damage Spell Points | Cut for monsters (no pools). Keep only if the owner wants them for casters that Daggerfall owns. |
| Drain / Transfer | No Schism fit. Owner already said they "could still work"; the Doom meaning per attribute is a separate question. |

### Magicka and cost

- Daggerfall owns magicka. The Schism mana pools (200 blue, 200 green, 12 rune ammo) are replaced by Daggerfall's magicka and
  not used. Daggerfall computes the cost per cast (`CalculateEffectCosts`, with the target multiplier); Doom asks Daggerfall
  to pay it, or Daggerfall debits it when the cast is accepted. Fractional magicka is already approved
  (owner, 2026-11-25).
- Schism's idle mana refill (about 50 a second) must not come along. Magicka returns by Daggerfall's rules.
- Cast time stays Schism's cast animation for the delivery (about 0.5 to 1 second). This is the natural limit on how fast
  a spell can be recast, and it keeps magic from competing with automatic guns on rate of fire.

### Destruction skill scaling

Daggerfall's roll scales with character level, and skill only lowers the cost. Options:

| Option | Effect | Comment |
|---|---|---|
| Level scaling as Daggerfall has it, plus the owner's flat magic multiplier | Damage grows with level only | Simplest. Fits "Daggerfall owns the rules". Skill still makes casting cheaper. |
| **Skill damage bonus on top (recommended)** | Multiply damage by a Destruction-skill factor, like gun skills multiply gun damage (damage.md: bonuses multiply) | Gives Destruction real value, matches the skills proposal leaning that Destruction also covers energy weapons. |
| Skill picks the cast tier | Low skill casts the small projectile art, high skill the big one | Pure flavor on top of either option above; matches how Schism escalates. |

## 4. Without Schism: what "deactivated" means in practice

Proposed meaning (for the owner to confirm), with Doom reporting "Schism loaded or not" to Daggerfall at start-up:

- **Spellbook.** Spells with a Destruction effect that needs a projectile (all Damage Health and Continuous Damage Health
  spells, including all stock ones in the table above) stay visible but cannot be made ready or cast. The message names
  the missing mod.
- **Cast attempt.** Refused before magicka is spent and before any spell skill use is recorded.
- **Spellmaker and shops.** Spellmaker should refuse to build a damage spell, or warn. Spell shops should hide or grey
  damage spells so the player does not buy something unusable. This is a UI decision the owner has not made.
- **Mixed spells.** A spell with a damage effect and a healing or buff effect refuses as a whole, or casts without the damage
  part. The first is simpler; the owner decides.
- **Not affected.** Non-Destruction magic, Daggerfall quest and trap spells that hit the player, Doom monsters' own attacks.
- **Gun enchantments** (`DoomerfallGunMagic.zs`) use spell rolls but not Schism projectiles. They probably should keep
  working, but "deactivated" could be read to include them. Needs a ruling.
- **Destruction as a class skill.** Mage-like classes list Destruction as a primary skill. Without Schism, those characters
  would have a dead skill. The install guide wording ("Schism is required for destruction magic") covers this, but a
  warning at character creation may be wanted.

## 5. Things that do not map or are risky

- No poison or plain-Magic Schism spell weapon. Two of five elements need a decision.
- No Schism touch or around-caster spell. Small new Doom-side pieces.
- Fatigue, Spell Points, Drain, Transfer, Disintegrate: no Schism match and no monster meaning (already on the backlog).
- Schism's weapons are locked to its Sorcerer class and use Brutal Doom support code, tokens and ACS. Using the weapon
  actors directly means allowing them for Doomerfall's player class, bringing the dependent actors, and checking they
  coexist with DRLA. Using only the projectile and effect actors, with a Doomerfall-owned cast weapon, avoids this and is
  what the recommendation assumes. Not yet tried.
- Schism's damage types (Freeze, Lightning, Fire) are Schism's own. They must be translated to Doomerfall's damage elements
  (backlog "Revisit damage and resistances").
- Schism's Freeze is a real status in Schism (monsters freeze and shatter, `Frozen.txt`). Doomerfall has no equivalent
  for DRLA monsters yet.
- Schism's `A_Explode` radii (70 to 250 units) and lingering explosions would hit the player's own pack unless self
  damage is handled; DRLA already has its own rules for that.
- None of this was run. Damage numbers above are read from the DECORATE source, not measured in game.

## 6. Formulae (owner follow-up, 2026-12-02)

Owner: damage spells "need to be heavily increased"; gun enchantments (about 100x the damage pool) are the baseline;
"spells may need to be 500x as mana efficient. And then scale damage off them." Numbers marked (assumed) are my
estimates and need owner or test data.

### The gun-enchantment baseline (what we already changed)

From `mods/doomerfall/src/zscript/DoomerfallGunMagic.zs`, `work/notes/20261127-gun-enchant-balance.md` and
`20261201-172523.md`. Let B = the spell's average roll at the player's level (Wizard's Fire is 33 at level 10, 70 at 25).

| Quantity | Daggerfall spell or enchantment | Doomerfall gun enchantment | Ratio |
|---|---|---|---|
| Damage available at once | 1 B per strike or cast | Pool of 90 B | 90x |
| Damage per direct hit | 1 B | 3 B (rolled x3), taken from the pool | 3x |
| Sustained supply | about 1 B per second (one strike a second) | Refill 6 B per second (full in 15 s) | about 6x, and free |
| Cost of a use | 10 gun condition per strike, or the spell's magicka | Wear = points spent x spell point cost / 800,000 (about 0.06 condition per hit for Wizard's Fire at level 10) | about 170x less wear |
| What limits it | Magicka or condition | Pool, then refill rate | n/a |

So the owner's "about 100x" is the 90 B pool. The wear rule is far stronger: the first draft wore the gun at cost/200 per
point; it was cut to cost/800,000, which is 4,000x. The balance pass (`gun-enchant-balance.md`) still judged the 90-120 B pool
at 15 s too strong for the strongest guns, and 30 B at 30 s the smallest fix. Treat 90 B and 6 B/s as a ceiling for
"free" damage, not a floor. A spell that you pay magicka for should land at or just under that sustained rate.

### Proposed formulae

Definitions: R = Daggerfall's rolled magnitude (base + per-level dice at the player's level, as in `GetMagnitude`);
M = Daggerfall's magicka cost for the spell (including the target multiplier and the skill discount); s = Destruction skill.

1. **Damage dealt per target** `D = S x Fs(s) x R`, applied as Doom damage of the spell's element, skipping armor as gun
   enchantments do (monster damage factors for the element still apply).
2. **Magicka charged per cast** `c = M / F`. (Fractional magicka is already approved.)
3. **Efficiency** `E = S x F` = damage per magicka compared with Daggerfall. The owner's 100x to 500x is E.
4. **Destruction skill factor** `Fs(s) = 0.5 + s / 100` (0.5 at skill 0, 1.0 at 50, 1.5 at 100). Daggerfall's own skill
   discount on M (`(110 - s) / 400` in the cost formula) stays, so skill makes spells both stronger and cheaper.
5. **Area level does not appear.** The world does not scale to the player (`gamedesign.md`): the spell grows with the
   player's level (the roll), skill, gear and spell choice. Area level acts only through the targets (monster HP, armor DR,
   pack size). Do not add any area-level term to the spell.
6. **Cast time** is Schism's animation for the delivery, about 0.7 s for a bolt and 0.9 s for a blast (assumed). It is the
   rate limiter. The magicka pool and regeneration are not meant to be, at E = 500 (see options).

### Recommended set: S = 5, F = 100 (E = 500)

- S = 5 comes from the baseline: one cast every 0.7 s at 5 B per cast is 7 B per second, close to the gun enchantment's
  sustained 6 B per second. A caster who stands and casts gets about what a gun-enchantment user gets for free.
- F = 100: a spell that costs Daggerfall 30 magicka (assumed, a Wizard's Fire at skill 50) costs 0.3. A 200-point pool
  gives about 670 casts, 7.8 minutes of continuous casting. Magicka is a between-fights resource, not a limiter, which is
  the owner's "500x". Casting is limited by cast time, not magicka.
- Spell prices (spellmaker gold, spell shops): unchanged, as the spells are now much better value. Needs an owner ruling.

Target numbers (single target, spell Wizard's Fire, cast every 0.7 s; skill 40, 65, 90 gives Fs 0.9, 1.15, 1.4; R is the
average roll; area-level gun and pack figures are assumed and need the encounter data):

| Area level (player level) | R | D per cast | Spell DPS, one target | Main DRLA gun DPS (mid / max, from the balance note) | Assumed pack: size, total HP | Single-target spell clears it in |
|---|---:|---:|---:|---|---|---:|
| 1 (1) | 10.5 | 47 | 67 | Pistol about 75 | 20 small monsters, about 2,000 HP | 30 s |
| 15 (15) | 45.5 | 262 | 374 | Pistol 265, Plasma 430 / 727 | 100 mixed, about 40,000 HP | 107 s |
| 30 (30) | 83 | 581 | 830 | Minigun 560 / 1,120, BFG 1,900 / 2,700 | 400 mixed with bosses, about 500,000 HP | 600 s (10 min) |

At the top levels single-target spell DPS sits just below the best guns, on purpose: a spell is a third option beside
two guns, not a replacement. The real reason to cast is **area**. Stock Fireball (R = 1 + 4 per level: 5, 61, 121) with a
fixed Doom blast radius hitting an assumed 8 targets per cast, cast every 0.9 s:

| Level | D per target | Targets | DPS vs the pack | Clears the assumed pack in |
|---|---:|---:|---:|---:|
| 1 | 5 x 0.9 x 5 = 23 | 8 | 200 | 10 s |
| 15 | 351 | 8 | 3,100 | 13 s |
| 30 | 847 | 8 | 7,500 | 67 s |

Higher-tier spells follow the same formula: Gods' Fire (R = 25 + 10 per level) at level 15 is R = 175, so D = 1,000 per cast
and about 1,400 DPS on one target, which makes it a boss spell. Weak stock spells (Frostbite, R = 5 + 2 per level) stay
weak. The tier difference Daggerfall built into its spell list is preserved.

Self-checks: the sustained single-target DPS never exceeds the BFG tier; area DPS is allowed to, because it needs the pack
in range and has a visible blast, and a pack of 400 is what the owner called slaughter-map scale. The hardest part is the
radius and target count I assumed (8): they decide how strong area spells really are and need a play test.

### Alternatives

| Set | S | F | E | What it means | Pros / cons |
|---|---:|---:|---:|---|---|
| **Recommended** | 5 | 100 | 500 | As above. Magicka is plentiful, cast time limits. | Matches the owner's 500x. Risk: magicka loses meaning, so Restoration and magicka potions matter less, Spell Points damage vanishes as a threat (already cut for monsters). |
| Alt 1: magicka still matters | 5 | 20 | 100 | Cost 1.5 magicka per cast; 200 magicka is about 133 casts, 93 s of continuous casting | Keeps magicka as a pacing tool and a reason to carry potions. Lower end of the owner's range. |
| Alt 2: spell as a bomb | 15 | 33 | 500 | 15 B per cast with a long cast (about 1.5 s) and 0.9 magicka per cast; 3x damage per cast, about 1/2 the casts per second | Fewer, heavier hits fit Doom's rockets; one cast is about 1,700 at level 30 on one target. Risk: wastes damage on small monsters (imps), and weak spells jump the same 3x. |
| Alt 3: copy the pool exactly | n/a | n/a | 90x pool, 15 s refill | Treat magicka as the pool: a full pool is 90 average casts, refill in 15 s, cost 1/90 of the pool per cast, no gold cost | Simplest to explain and reuses the existing code path; but it loses Daggerfall's magicka and spell cost, which are Daggerfall's by the pillars. |

Recommendation: the recommended set. If the first play test shows unlimited casting is dull, move to Alt 1 by changing F
alone; S, which sets the damage, does not need to change.

### Extra open questions from this section

- Do you accept D = 5 x (0.5 + skill / 100) x R as the first damage target, tuned from play?
- Should area level really stay out of the formula (recommended, by the rule that the world does not adapt to the player)?
- E = 500 (magicka never limits) or E = 100 (magicka matters)? The set above changes only F.
- Cast times of about 0.7 s (bolts) and 0.9 s (blasts); fixed blast radius; spell gold prices unchanged. Confirm or give numbers.
- What pack sizes and monster HP should I use per area level? I assumed 20 / 100 / 400 monsters (2,000 / 40,000 / 500,000 HP) from the
  slaughter-map idea and the balance note; the encounter data may differ.

## 7. Open questions for the owner


1. Do you accept option B (Daggerfall decides the spell and the rolled number, Schism supplies projectile art, explosions
   and sounds, and none of Schism's mana, charge tiers or class locks)? Or should Schism's charge-and-release casting
   (option C) be part of the design?
2. Damage scale: what should a mid-level Wizard's Fire do against a Doom monster? A flat multiplier on Daggerfall's roll,
   a skill-based bonus, or a lookup against DRLA damage per second? I recommend the owner sets one number and we tune from
   play.
3. Should Destruction skill raise damage (recommended), or only make spells cheaper as it does in Daggerfall?
4. Poison and Magic: which visuals? Options: Cloud Kill gas for Poison and Arcane Pulsar or a recolored Stormcast ball for
   Magic; or drop Poison and Magic from damage spells.
5. Touch and Area around caster: add a short-range touch version and a player-centered nova using Schism's impact art, or
   restrict damage spells to single target and area at range?
6. Disintegrate, Drain, Transfer, Damage Fatigue and Damage Spell Points: cut, convert, or leave deactivated until the
   attribute-meaning card is decided?
7. "Deactivated without Schism": refuse at cast time only, or also hide damage spells in the spellmaker and in shops?
   Do gun enchantments with a damage spell stay active?
8. Cast rate: is a cast time of about 0.5 to 1 second (Schism's animations) the intended limit, with magicka as the only other
   limiter, or should casting be faster for high skill?
9. Frost on monsters: should Cold slow or freeze Doom monsters (Schism has freezing), and is that the same system as the
   backlog's "generic freezing"?
10. Does Doomerfall already run with Schism loaded together with DRLA and DRLA Monsters? If not, whoever builds this needs
    to know whether the two are meant to share one load order, and whether Schism's Brutal-Doom base classes may clash with
    DRLA's.
