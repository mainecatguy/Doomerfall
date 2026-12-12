# Damage spells on Schism and Walpurgis spell weapons: concrete proposal (2026-12-12)

**Proposal only. Nothing was built or run.** Card: `magic` 04. Builds on `20261202-schism-damage-magic-proposal.md` and the
owner's decisions: Schism required for damage magic (`decisions/20261202-schism-walpurgis-magic-owner.md`); cost 1/500
of Daggerfall's magicka and about 3x damage (`20261203-damage-magic-formula-owner.md`); damage scales with the spell's
base Daggerfall damage only, with a Schism effect, and wholesale conversion is allowed
(`20261203-damage-spell-scaling-owner.md`); the mapping covers Walpurgis and Schism (`20261204-magic-release-scope-owner.md`).

Sources read for this note: Schism `Actors/Weapons/*Projectiles.txt`, `UltimateSpells.txt`, `DECORATE.Geomancy`;
Walpurgis `actors/Magister*.txt`, `OldScourge.txt`, `Druid*.txt`; `SPELLS.STD` (parsed read-only); DRLA Monsters
`*Base.txt`; Daggerfall Unity `EntityEffect.GetMagnitude`, `DaggerfallMissile.cs`, `FPSSpellCasting.cs`; Doomerfall
`DoomerfallCrowd.zs`, `DoomerfallTouch.zs`, `DoomerfallGunMagic.zs`, `DoomerfallBurn.zs`.

## 1. How a cast works (the rule layer)

Daggerfall decides, Schism and Walpurgis draw. This is option B of the 12-02 note, which the owner's later answers fit.

1. The player casts as today (spellbook, cast key X, Daggerfall's checks and its magicka at 1/500).
2. Daggerfall rolls each damage effect's magnitude R with its own formula (below) and sends element, delivery, R and
   effect kind to Doom on the character sheet, the way crowd spells already do (`DFB_SHEET_CROWD_*`).
3. Doom flies the spell with **Doomerfall's own actors** (the crowd spells' range bolt, `DoomerfallTouch` for touch, a
   blast centred on the player for around-caster). They **borrow sprites and sounds by name** from the Schism or Walpurgis
   actor in the table below. Schism's and Walpurgis's own actors are never spawned, so their hard-coded `Damage` and
   `A_Explode` numbers, mana, charge tiers and class locks never apply.
4. On impact Doom deals `D = 3 x R` per target with `DamageMobj` and the element's damage type, the same call and flags
   gun enchantments use (`DoomerfallGunMagic.ElementType`: Fire, Ice, Poison, Electric, Magic).

Geometry follows Daggerfall (`DaggerfallMissile.cs`): bolt 25 m/s, touch reach 3 m, area radius 4 m, every target in the
radius takes full damage (no Doom falloff). Area at range also hits the caster (Daggerfall passes no ignore-caster flag);
area around caster spares the caster. This gives the owner's "VERY dangerous to the caster" for Fireball.

Engineering notes for the builder: Doomerfall must still load without Schism or Walpurgis, so it cannot inherit from
their classes; look sprites up with `GetSpriteIndex` at map start and refuse damage casts (no magicka spent) if Schism's
are missing. The modcompat patcher renames clashing sprite prefixes (`ZS..`, `ZW..`), so the lookup must use the
patched names; the patcher should emit that rename map.

## 2. Mapping table

Element x delivery. Names are actor classes in the mod; the art used is that actor's flight frames and its death
(impact) frames. Where Schism and Walpurgis both have a fit, Schism wins (owner, 2026-12-02).

| Element (Doom type) | Touch | Target at range | Area at range (4 m) | Area around caster (4 m) |
|---|---|---|---|---|
| Fire (Fire = Thermal) | Schism `MageFlame` burst on the touched monster | Schism `MageSmallFireBall` (Piromancy) | Schism `MageFireBall`, its explosion | Schism `MageBigFireBall` explosion on the caster |
| Cold (Ice) | Schism `IceShard1` shatter | Schism `IceSpike` (Frostmancy) | Schism `IceOrb`, its shatter | Schism `FreezenadeExplosion` + `FreezeCloud3` on the caster |
| Shock (Electric) | Schism `TeslaZapperPuff` + `LightningPuff` | Schism `LightningMissile` (Stormcast) | Schism `TeslaPulseBall`, its burst | Schism `MiniBlueShockWave` / `StunGrenadeExplosion` on the caster |
| **Poison** (Poison) | Walpurgis `SnekAcid` splash | Walpurgis `HebikoShotA` (Hebiko Sceptre's acid snake) | Schism `CloudKillMissile` -> `CloudKill` gas | Schism `GasCloudLarge` on the caster |
| **Magic** (Magic) | Walpurgis `ForceBlastL` impact frames | Walpurgis `ForceBlastL` (Vis Expello; Daggerfall's "Force Bolt" is the same idea) | Walpurgis `ForceBlastL` + `ForceBlastRing` | Walpurgis `ForceBlastRing` on the caster |

The two cases without a Schism Sorcerer weapon:

- **Poison.** Schism has poison only as its ultimate Cloud Kill and its gas clouds; Walpurgis's Hebiko Sceptre is a full
  acid and poison weapon. Options: (a) Hebiko for bolt and touch, Schism gas for areas (table above); (b) Schism gas for
  every delivery, so Schism alone is enough; (c) drop Poison from damage spells. **Lean: (a) with (b) as the fallback
  when Walpurgis is absent**, so Schism stays the only requirement, as the owner set.
- **Magic.** Schism's candidates are its ultimates (`ArcanePulsar` beam, `BlackHole`), which look like ultimates.
  Walpurgis's Vis Expello is a plain force bolt and fits Force Bolt and every Magic-element spell. **Lean: Vis Expello,
  falling back to Schism `ArcanePulsar` art without Walpurgis.**

### Effects with no clean match

| Effect (stock spells) | What it does in Daggerfall | Options | Lean |
|---|---|---|---|
| Continuous Damage Health (Wildfire) | R each magic round for a duration (Wildfire: 1 + 3 rounds per level) | (a) 3R per second for that many seconds, paid like `DoomerfallBurn`; (b) one lump of the total on hit | **(a)**, with a recast on the same monster refreshing it, not stacking (otherwise the cast rate multiplies it). Art: the element's bolt, then the existing burn look for Fire. |
| Disintegrate (Sphere of Negation, Hand of Decay) | Chance only, no magnitude: on success the target is destroyed | (a) relabel as Schism Geomancy earth magic (`Schism_EarthSpike` / `Schism_Boulder`), owner's own example; Daggerfall's chance roll kills an ordinary monster outright, big monsters take a fixed hit, titans and quest foes are immune (the crowd spells' rank rule, `DD_SpellRank`); (b) give it a magnitude and treat it as Magic damage | **(a)**. The fixed hit for big monsters needs a number (question 3). |
| Damage Fatigue | Fatigue damage | Monsters have no fatigue. (a) no effect on monsters; (b) convert to a short slow | **(a)**. Spells made only of it do nothing to monsters; the spellmaker could warn. |
| Damage Spell Points (Spell Drain, Wizard Rend) | Magicka damage | Monsters have no magicka. (a) no effect; (b) convert to a few seconds of the existing Silence (Ranged Attack Suppression) on casters | **(a)** for now; (b) is a cheap later idea. |
| Drain attribute (Strength Leech) | Lowers an attribute | Waits on the attribute-meaning card (`work/backlog/damage-magic-rework.md`) | Leave deactivated until that card. |
| Transfer Health (Vampiric Touch) | Damages the target, heals the caster by the same | Magic-element hit of 3R; Daggerfall heals the caster by 3R | **As stated.** 3x healing matches "all HP restoration is 3x" (owner, 2026-11-26). Art: the Magic row. |
| Transfer Fatigue / attributes (Energy Leech) | Takes from the target, gives to the caster | Nothing to take from a monster | No effect on monsters, as Damage Fatigue. |

## 3. Damage from magnitude

**Rule.** `D = 3 x R`, per target hit, where R is Daggerfall's own roll (`EntityEffect.GetMagnitude`):
`R = random(base min..max) + random(plus min..max) x floor(caster level / per-level step)`. Nothing else multiplies it:
no Destruction skill factor (owner: "base Daggerfall damage only"; skill keeps only its Daggerfall job of making spells
cheaper), no area level, no Daggerfall saving throw or resistance on Doom monsters (owner, 2026-12-04, for spells on
enemies). DRLA's own damage factors for the type still apply (for example Cacodemon x0.8 Lightning, Cyberdemon x1.25
Lightning). Magicka charged is Daggerfall's cost / 500, so a 30-magicka spell costs 0.06: magicka never limits casting.

I read "base Daggerfall damage" as the spell's whole Daggerfall roll, including its per-level dice, since that is the
damage Daggerfall's spellmaker shows. If the owner meant the level part to be dropped, every number below at levels 10
and 20 falls to the level-1 figure.

**What limits damage per second is the cast rate.** Today the cast key is refused only while Daggerfall's cast
animation plays: 7 frames at 0.04 s = **0.28 s**, about 3.5 casts a second (`FPSSpellCasting.cs`, read, not measured).
The tables show both 1 cast a second and that maximum.

Average D per cast (stock spells from `SPELLS.STD`; every per-level step is 1 level except Frostbite's 2):

| Spell (element, delivery) | Roll | D at level 1 | D at level 10 | D at level 20 |
|---|---|---:|---:|---:|
| Frostbite (Cold, touch) | 1-9 + 1-3 per 2 levels | 15 | 45 | 75 |
| Wizard's Fire (Fire, target) | 1-15 + 1-4 | 32 | 99 | 174 |
| Ice Bolt (Cold, target) | 1-35 + 1-5 | 63 | 144 | 234 |
| Gods' Fire (Fire, target) | 1-50 + 10 | 107 | 377 | 677 |
| Fireball (Fire, area at range), per target | 1 + 1-7 | 15 | 123 | 243 |
| Fire Storm (Fire, around caster), per target | 1-20 + 1-5 | 41 | 122 | 212 |

Casts to kill (average) against DRLA monsters (base health: Imp 60, Demon 150, Cacodemon 400, Baron 1,000, Cyberdemon
4,000), next to a gun of similar tier. Gun DPS is from `20261127-gun-enchant-balance.md` and the 12-02 note (level 1:
starting Pistol about 75; level 10: mid-skill Pistol 265; level 20: Plasma Rifle 430 mid / 727 max). Seconds are at the
3.5-cast maximum, then at 1 cast a second.

| Level, spell | Imp | Demon | Cacodemon | Baron | Cyberdemon | Spell DPS (max / 1 per s) | Gun, its Baron time |
|---|---:|---:|---:|---:|---:|---:|---|
| 1, Wizard's Fire | 2 | 5 | 13 | 32 (9 s / 32 s) | 127 | 110 / 32 | Pistol 75: 13 s |
| 1, Ice Bolt | 1 | 3 | 7 | 16 (4.6 s / 16 s) | 64 | 221 / 63 | |
| 10, Wizard's Fire | 1 | 2 | 5 | 11 (3.1 s / 11 s) | 41 | 347 / 99 | Pistol 265: 3.8 s |
| 10, Gods' Fire | 1 | 1 | 2 | 3 (0.9 s / 3 s) | 11 | 1,318 / 377 | |
| 20, Ice Bolt | 1 | 1 | 2 | 5 (1.4 s / 5 s) | 18 | 819 / 234 | Plasma 430-727: 1.4-2.3 s |
| 20, Gods' Fire | 1 | 1 | 1 | 2 (0.6 s / 2 s) | 6 | 2,368 / 677 | (BFG 1,900-2,700) |
| 20, Fireball, per target | 1 | 1 | 2 | 5 | 17 (83 with DRLA's boss splash factor 0.2) | 851 / 243 per target | |

Reading the numbers:

- At 1 cast a second spells sit below the gun of the same tier on one target, and area spells win against packs, which
  is the owner's intent ("I would expect fireball to do that high DPS").
- At the 0.28 s maximum, a single-target spell matches or beats the same-tier gun, and a level-20 Gods' Fire is BFG-class
  on one target for 0.06 magicka a cast. The owner already accepted this for area spells, not clearly for single
  target. Question 1 asks.
- DRLA bosses carry `RadiusDamageFactor 0.2` (Cyberdemon). If area spells deal damage through Doom's splash, bosses take
  a fifth; through direct `DamageMobj` they take all. **Lean: keep the boss factor** (DRLA's rule that bosses shrug off
  splash).

## Questions

1. **How quickly may damage spells be recast?** Today nothing but Daggerfall's 0.28 s cast animation stops the player
   from casting 3.5 times a second, and at 1/500 magicka cost nothing else does. At that rate a level-20 Ice Bolt equals
   a Plasma Rifle on one target and Gods' Fire equals the BFG; at one cast a second they sit below the guns, as the
   "Destruction gets fewer options than guns" remark suggests. My lean is a minimum time per cast set by the Schism
   cast animation for the delivery (about 0.6 s for touch and bolts, 0.9 s for areas), so single-target spells stay just
   under same-tier guns and area spells keep their pack-clearing power. Looked in: `gamedesign/decisions.md` (only
   the 12-03 cost and damage decision, no cast rate), the 12-02 note's open question 8 (never answered).
2. **Do Poison and Magic spells use Walpurgis art when it is installed?** Schism has no ordinary poison or magic spell,
   only ultimates (Cloud Kill gas, Arcane Pulsar). Walpurgis has a plain force bolt (Vis Expello, a near twin of
   Daggerfall's Force Bolt) and an acid-snake sceptre (Hebiko). The player would see Walpurgis art for those two
   elements, and Schism art for them when Walpurgis is absent, so Schism stays the only requirement. That is my lean.
   Looked in: decisions 12-02 (Schism wins shared graphics) and 12-04 (mapping covers both mods).
3. **What should Disintegrate do to a big monster?** In Daggerfall it has no damage, only a chance to destroy the target
   outright. Following your example, I would relabel it as Schism's earth magic and keep the chance roll: an ordinary
   monster dies on success, titans and quest foes are immune as with crowd spells, and big monsters (pack leaders,
   Doom bosses) take a fixed hit instead. My lean for that hit is 10% of the monster's health, so it is worth casting on
   a Baron but never ends a boss fight in one roll. Looked in: decisions 12-03 (scaling and conversion), 12-05
   (crowd spell ranks).
4. **Does a player's own area spell hurt them at 3x?** Daggerfall's Area at Range hits the caster; Area around Caster
   does not. With 3x damage, a level-20 Fireball at your feet deals about 240 to you before resistances, more than most
   characters' HP (`hp.md`: Endurance 50 at level 20 gives 163). My lean is yes, full 3x through Daggerfall's resistances
   (you said Fireball is "VERY dangerous to the caster"); own Cold spells count as physical on the player, since nothing
   deals Frost to the player. Looked in: decisions 12-03 and 11-26 (Thermal and Frost).
