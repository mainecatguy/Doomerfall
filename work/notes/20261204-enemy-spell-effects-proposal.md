# Enemy spell effects in Doomerfall: proposal (2026-12-04)

Research only. Covers Pacify, Charm, Paralyze, Silence and Detect (Enemy, Treasure, Magic). Damage spells, Soul Trap
and friendly-monster artifacts are out of scope. Existing rules: `work/backlog/magic-effects-on-enemies.md` (2026-11-25)
and `gamedesign/decisions/20261204-mark-recall-enemy-spells-quest-rewards-owner.md` (build Paralyze, Silence as Ranged
Attack Suppression, and Detect; check Pacify and Charm for balance first; no Daggerfall resists on Doom monsters).

## 1. How Daggerfall Unity does it

Source: `daggerfall-unity-master/Assets/Scripts/Game/MagicAndEffects/Effects/`, `EntityEffect.cs`,
`EntityEffectManager.cs` (AssignBundle), `Formulas/FormulaHelper.cs`.

Shared rules:

- **Chance** (rolled once at cast): `ChanceBase + ChancePlus * floor(casterLevel / ChancePerLevel)` percent. A failed
  roll means no effect.
- **Saving throw**: effects with no magnitude (all of these) get an all-or-nothing save on non-self spells
  (`FormulaHelper.SavingThrow`): the element's resistance, career tolerance flags (immune, resistant, weak) and
  modifiers. A made save means no effect. This is the part we are not porting.
- **Duration** in magic rounds: `DurationBase + DurationPlus * floor(level / DurationPerLevel)`. One round is one game
  minute (about 5 real seconds at Daggerfall's default time scale). Recasting an incumbent effect adds the rounds.
- **Cost**: gold `= OffsetGold + CostA * base + CostB * floor(plus / perLevel)` per component; magicka `= gold * (110 -
  skill) / 400`; times 1.5 at range, 2 for area around caster, 2.5 for area at range. Skill only lowers cost. Caster
  level raises chance and duration.

| Effect | School | Components (CostA, CostB, offset) | What it does to the target | Example magicka* |
|---|---|---|---|---|
| Pacify Animal / Undead / Humanoid / Daedra | Thaumaturgy | Chance only: (60,100,160) / (80,140,60) / (80,140,60) / (60,120,36) | Sets the enemy non-hostile if its group matches. **No duration: permanent** until the player attacks it (`EnemyMotor` sets it hostile again). Magic element only. | 400-525 |
| Charm | Thaumaturgy | Chance only (40,60) | Same as Pacify (non-hostile, permanent) but works **only on human class enemies** (mage, knight, thief...). It does not make an ally. | 250 |
| Paralyze | Alteration | Duration (28,100), chance (28,100) | Enemy cannot move or attack (`EnemyMotor`, `EnemyAttack` check `IsParalyzed`). It still takes damage; damage does not end it. Aggroes the target. | 240 |
| Silence | Mysticism | Duration (20,100), chance (20,100) | Target cannot cast spells. On monsters this matters only for the few spellcasters. Aggroes the target. | 190 |
| Detect Enemy / Treasure / Magic | Thaumaturgy | Duration only: (20,8,200) / (20,8,160) / (20,8,200) | Caster only. Marks on the HUD compass, refreshed each round, for objects within 14 m. | 45 |

*Example: skill 50, cast at range (detect: on self), chance 25 + 5 per 2 levels, duration 3 + 1 per level.

So in Daggerfall, Pacify and Charm are the strongest: one cast removes one enemy from the fight for good. Paralyze is a
long stun (3 rounds is about 15 seconds). Silence is weak on monsters.

## 2. What changes at Doomerfall's scale

- About 30x the enemies with 3x+ HP. Single-target control on one mook of a 100-monster pack does almost nothing.
  Area control on a whole pack can skip the whole fight. Both ends are a problem.
- Damage magic costs 1/500 of Daggerfall's magicka, so magicka hardly limits it (cast time does). If control spells get
  the same cut, an area Pacify or Paralyze costs under 1 magicka and can be spammed. Control spells need their own
  limiter.
- Most Doom monsters attack at range (hitscan or projectile), so Silence as Ranged Attack Suppression becomes far
  stronger than Daggerfall's Silence.
- A replacement for the saving throw is needed. The encounter system already prices every monster in **points**
  (`mods/doomerfall/src/doomerfall_encounters.txt`: zombieman 1.0, imp 1.3, baron 8.8, archvile 20, cyberdemon 43; DRLA
  variants cost more) and tags roles (normal, boss, miniboss, titan, leader, quest foe). Average points per encounter:
  3.5 at area level 1, 20 at 10, 42 at 20, 90 at 30.

## 3. Common mechanism (proposed for all control effects)

**Points budget instead of a saving throw.** Daggerfall still rolls the spell's Chance as now (the spellmaker stays
meaningful). If it succeeds, Doom gets a budget in encounter points and applies the effect:

- Single target: works if the target's points are at most the budget, otherwise "resisted".
- Area: affects monsters in the area nearest first, paying each one's points, until the budget runs out.
- Bosses, minibosses, titans and quest foes: immune. Pack leaders cost 3x.
- Budget: `caster level x K` points, with K per effect (below). Level 10 with K = 1 gives 10 points, about half an
  average level-10 encounter.

This is simple, readable ("big monsters shrug it off"), scales with the existing encounter numbers, and needs no
Daggerfall resist data. Lean: use it for Pacify, Charm, Paralyze and Silence.

**Duration.** Daggerfall's rounds are too long for Doom combat. Proposed: one round of a control effect on a monster =
1 second in Doom, capped at 10 seconds (Pacify excepted, see below). Recasting refreshes rather than stacks.

**Cost.** Control spells keep a meaningful magicka cost: Daggerfall's cost divided by 10 (not 500). Example: area
Paralyze about 50 magicka at skill 50. The budget limits power per cast; magicka limits how often.

## 4. Per effect

### Paralyze (approved to build)

Freezes the monster in place: no move, no attack, animation paused. It still takes full damage; damage does not end it.

- A. **Budget, K = 1, 1 s per round, cap 10 s** (lean). An area Paralyze at level 10 freezes about 10 points of nearby
  monsters: an escape or a kill window, not a fight skip.
- B. No budget, only immunity for bosses and leaders, cap 4 s. Simpler, but an area cast freezes a whole room of 200
  monsters; with area damage magic that is a near-total kill. Overpowered.

### Silence = Ranged Attack Suppression (approved to build)

Affected monsters cannot enter their ranged attack states. Melee monsters are unaffected (encounter traits already list
hitscan, projectile, melee). Pure ranged monsters (zombiemen, arachnotrons) close in and do nothing, or punch if they
have melee.

- A. **Budget, K = 2, 1 s per round, cap 10 s** (lean). Cheaper per point than Paralyze because the monsters still
  chase and melee.
- B. Budget K = 1, cap 20 s. Longer but smaller.
- Risk (owner's own flag): DRLA monsters have many custom attack states. A safe way is to clear the monster's missile
  state use (Doom's own "can't shoot" path) rather than editing each attack. Needs a test against a DRLA and a Colourful
  Hell sample before committing; if it fails, stop and ask, per the 2026-11-25 rule.

### Pacify (assess only; owner worried it is overpowered)

Assessment: **overpowered in area form, useless in single-target form, unless budgeted.** Daggerfall's Pacify is
permanent; in Doomerfall a permanent area Pacify skips a 100-monster fight for a few magicka, and since monsters
respawn nowhere, the dungeon is simply emptied of threat.

Proposed shape: pacified monsters stop attacking and idle (like the decided calmed quest foes, but not immune). Damaging
one makes that one hostile again (as in Daggerfall). Options:

- A. **Budget K = 1, fixed 60 s, then hostile again** (lean). Lets the player slip past or
  pick fights, without emptying dungeons.
- B. Budget K = 0.5, permanent as Daggerfall. Faithful, but a strong player can still erase small packs for good.
- C. Do not build Pacify for monsters; keep it only for the quest "calm" stand-ins already decided. Simplest; a whole
  Thaumaturgy spell line goes dead.

Exploit to watch: pacify a pack, then kill them one by one (each wakes only when hit). With a budget this is bounded.
A possible guard: hitting one pacified monster wakes its whole pack. Lean: yes, wake the pack.

### Charm (assess only)

Finding: **Daggerfall's Charm does not make an ally.** It is Pacify limited to human enemies. The backlog wording "as
Charm makes one friendly" assumed more than Daggerfall does. With a generic Pacify, a Daggerfall-style Charm is
redundant. Options:

- A. **Turncoat** (lean): the charmed monster attacks its own pack (Doom infighting, which Doom already does natively)
  for the duration, then reverts to hostile. No follow, no persistence, no friendly-monster system. Budget K = 0.5,
  1 s per round, cap 15 s. Strong but self-limiting, and very Doom.
- B. Charm = a cheaper Pacify for humanoid-looking monsters (zombiemen, shotgunners, DRLA soldiers). Faithful in spirit,
  little new value.
- C. Do not build Charm for monsters.

Watch: DRLA mooks may not retarget cleanly; Turncoat needs the same small test as Silence.

### Detect Enemy, Treasure, Magic (approved to build)

Caster only, duration as Daggerfall (rounds are game minutes, so it lasts minutes), cost divided by 10. Not a balance
risk; 30x enemies make Detect Enemy more useful, not overpowered.

- Detect Enemy: automap marks for live monsters within range, refreshed about once a second. Range: Daggerfall's 14 m
  is tiny for Doom maps. Lean: 40 m, larger than the Thaumaturgy "Sense" perk's 20 m so the perk and spell stay distinct.
  With hundreds of monsters, draw one mark per monster (a red cloud shows a pack well); no clustering.
- Detect Treasure: loot piles, monster drops and Daggerfall treasure in range.
- Detect Magic: enchanted Daggerfall items and DRLA items of exotic tier or higher (exotic, superior, unique, demonic,
  legendary) in range. Engineering pick within the owner's "marks the automap" rule.

## 5. Flags

- Overpowered without a limiter: area Pacify (fight skip), area Paralyze combined with area damage, any control spell
  at 1/500 cost.
- Useless without a change: single-target Pacify or Paralyze on mooks (one of 100), Daggerfall-style Silence (few Doom
  monsters cast spells), Daggerfall-style Charm once Pacify is generic.
- Not a risk: Detect.

## Questions

1. **Limiter for control spells.** Daggerfall's saving throw is gone and 1/500 cost makes them free. Proposal: a points
   budget (caster level x K, using the encounter points), bosses, minibosses, titans and quest foes immune, leaders cost
   3x, plus control spells at 1/10 of Daggerfall's magicka instead of 1/500. Lean: yes to both.
2. **Duration on monsters.** Daggerfall rounds are about 5 s each, so 3 rounds of Paralyze is 15 s. Proposal: 1 s per
   round, cap 10 s (Paralyze, Silence), recasts refresh. Lean: yes.
3. **Pacify.** A: temporary (60 s) and budgeted, B: permanent and budgeted (faithful), C: monsters cannot be pacified.
   Lean: A, and hitting one pacified monster wakes its pack.
4. **Charm.** Daggerfall's Charm is only a humans-only Pacify, not an ally. A: Turncoat (fights its own pack for a few
   seconds), B: cheap Pacify on humanoid monsters, C: none. Lean: A.
5. **Detect Enemy range.** Daggerfall uses 14 m; the planned Sense perk is 20 m. Lean: 40 m for the spell.
