# Spells on enemies: the owner's design (2026-12-05)

Replaces `20261204-enemy-spell-effects-proposal.md`, which the owner rejected (points budget, 10-second caps).

Owner direction (2026-12-05):
- Cheap, fun, and a big payoff for characters who invest in magic.
- No points budget.
- Every effect reads "X enemies for Y seconds within Z meters".
- Really cheap, spammable crowd-control spells must be possible.
- Big spells get discounts.

## The rule

Every control effect hits an area: the **X nearest monsters within Z meters**.
- **Center:** range spells center on the impact point, and caster or touch spells center on the caster.
- **Effect:** the chosen monsters are affected for **Y seconds**.
- **No fail roll:** there is no Chance roll on monsters.

All three numbers come from spellmaker sliders. Each slider is "base + plus per N player levels", evaluated at cast as
`base + plus x floor(level / N)`. Daggerfall's spellmaker already has three sliders per effect (`EffectSettings`:
Duration, Chance, Magnitude):

| Number | Slider | Change |
|---|---|---|
| X, enemies | Chance | Relabeled "Enemies" |
| Y, seconds | Duration | Counts seconds, not rounds |
| Z, radius in meters | Magnitude | Unused by these effects today. Relabeled "Radius", one value (no min-max). |

Pacify and Charm get all three sliders, since today they only have Chance.

Caps:
- Enemies: 100
- Seconds: 60 for Paralyze, 120 for the others
- Radius: 20 m

## Big monsters and breaking

- **Big monsters:** bosses, minibosses and pack leaders are affected for half the seconds. Titans and quest foes are immune.
- **Paralyze:** cannot move or attack. It takes full damage, and damage does not end it.
- **Ranged Attack Suppression (Silence):** cannot use ranged attacks.
- **Pacify:** stops attacking and idles. Hitting one breaks it for that monster only.
- **Charm (Turncoat):** fights its own pack. It breaks when the player damages it, but not when its pack hits it back.
  The owner has not confirmed this.

## Cost (owner-approved formula, 2026-12-05)

Enemies and seconds count in full up to 10, then grow like a square root:

```
E' = Enemies if Enemies <= 10, otherwise 10 x sqrt(Enemies / 10)
S' = Seconds if Seconds <= 10, otherwise 10 x sqrt(Seconds / 10)

Paralyze magicka = ((E' x S')^1.25 / 160 + 0.02 x Radius) x (1 - Skill / 200)
```

Other effects pay a fraction of Paralyze's cost:

| Effect | Cost |
|---|---|
| Paralyze | x 1 |
| Ranged Attack Suppression (Silence) | x 1/2 |
| Pacify | x 1/3 |
| Charm (Turncoat) | x 3/4 |

Other rules:
- **Magicka:** costs are fractional. The magicka pool must hold fractions, since Daggerfall stores it as whole numbers.
- **No minimum:** Daggerfall's 5-magicka minimum does not apply to these spells.
- **Size of the spell:** the cost uses the spell's numbers at the caster's current level.
- **Skill:** the effect's magic school skill.

### Paralyze price table

"Value" is enemy-seconds of control per magicka at skill 0.

| Enemies | Seconds | Radius | Magicka, skill 0 | Magicka, skill 100 | Value |
|---|---|---|---|---|---|
| 1 | 5 | 2 m | 0.09 | 0.04 | 58 |
| 1 | 10 | 2 m | 0.15 | 0.08 | 66 |
| 1 | 60 | 2 m | 0.38 | 0.19 | 158 |
| 3 | 3 | 5 m | 0.2 | 0.1 | 46 |
| 5 | 3 | 6 m | 0.3 | 0.15 | 49 |
| 5 | 5 | 6 m | 0.47 | 0.23 | 53 |
| 5 | 10 | 8 m | 1.0 | 0.5 | 50 |
| 10 | 5 | 10 m | 1.0 | 0.5 | 48 |
| 10 | 10 | 10 m | 2.2 | 1.1 | 46 |
| 15 | 10 | 15 m | 2.9 | 1.4 | 53 |
| 20 | 20 | 15 m | 5.0 | 2.5 | 80 |
| 30 | 10 | 15 m | 4.2 | 2.1 | 71 |
| 30 | 30 | 20 m | 8.2 | 4.1 | 110 |
| 60 | 10 | 20 m | 6.5 | 3.2 | 93 |
| 60 | 60 | 20 m | 19 | 9.5 | 190 |
| 100 | 60 | 20 m | 26 | 13 | 231 |

How to read it:
- **Small and medium spells** buy about 50 enemy-seconds per magicka, flat, so no size is a trap or an exploit.
- **Big spells** show 100 to 230 on paper. In play they often find fewer enemies in range, and they outlast the fight.
  That is the intended discount for building big.
- **To watch in play:** long single-target freezes are cheap (1 enemy for 60 s costs 0.38). If that is cheesy, move
  Paralyze's seconds knee from 10 to 20.

## Standard spells (shops and starting spells)

Magicka is at skill 0 / skill 100, with the effect's multiplier applied.

| Spell | Enemies | Seconds | Radius | Level 1 | Level 10 | Level 20 |
|---|---|---|---|---|---|---|
| Paralyze | 2 + 1 per 2 lv | 3 + 1 per 4 lv | 5 + 1 per 4 lv | 2, 3 s, 5 m: 0.16 / 0.08 | 7, 5 s, 7 m: 0.67 / 0.34 | 12, 8 s, 10 m: 1.9 / 0.9 |
| Ranged Attack Suppression | 4 + 1 per 2 lv | 6 + 1 per 2 lv | 6 + 1 per 4 lv | 4, 6 s, 6 m: 0.23 / 0.11 | 9, 11 s, 8 m: 1.0 / 0.5 | 14, 16 s, 11 m: 1.8 / 0.9 |
| Pacify | 3 + 1 per 2 lv | 20 + 2 per lv | 6 + 1 per 4 lv | 3, 22 s, 6 m: 0.28 / 0.14 | 8, 40 s, 8 m: 1.2 / 0.6 | 13, 60 s, 11 m: 2.5 / 1.2 |
| Charm (Turncoat) | 1 + 1 per 4 lv | 8 + 1 per 2 lv | 4 + 1 per 4 lv | 1, 8 s, 4 m: 0.12 / 0.06 | 3, 13 s, 6 m: 0.48 / 0.24 | 6, 18 s, 9 m: 1.3 / 0.6 |

The shop spells (`SPELLS.STD`) must be converted to these settings. Spells in existing Daggerfall saves are converted
on load as far as possible, with default error handling (owner, 2026-12-05; details in the magic 06 card).

Their old Chance numbers (for example 25 + 5 per 2 levels) would otherwise become 25 enemies.

## Detect Enemy, Treasure, Magic

- **Target:** caster only.
- **Range:** marks on the automap within a fixed 40 m.
- **Duration:** Daggerfall rounds (about 5 real seconds each).
- **Cost:** keeps Daggerfall's cost formula; the owner set no cost for Detect.
