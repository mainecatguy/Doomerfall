# 2026-12-13: Ammo effects: bleeding on a bleeding enemy, and the Dwemer bullets' small explosion

Game designer, answer pass then challenge pass. These are the final verdicts after the challenge. They are **designer verdicts, not
owner decisions**. Card: `work/queue/ammotypes/held/04.opus.effects.md`. Numbers: `work/notes/20261213-ammo-types-proposal.md`, where only
lines marked **(owner)** are the owner's.

| Item | Final verdict | Changed by the challenge? |
|---|---|---|
| 1a Bleeding from pellets of the same shot | Follows from the proposal's numbers: adds up | Yes, split off from 1 |
| 1b Bleeding from later shots on an enemy already bleeding | Leans: adds up | No |
| 2 How far the Dwemer blast reaches | Not determined | No, but closer precedents found |
| 3 Whether the Dwemer blast can hurt the shooter | Not determined | No, but DRLA's precedent found |

## 1. Orichalcum shells: bleeding on an enemy already bleeding

- **Answer:** bleed damage already owed is never lost. Each pellet's bleed adds to the others from the same shot (1a), and probably to
  the bleed left from earlier shots (1b).
- **1a rests on:** "Damage is the total against one enemy when everything hits" and "116% hit, then 39% over 5 seconds" (proposal). The
  39% is the whole blast's share, spread over its pellets. If only one pellet's bleed counted, even a single shot would miss 155%.
- **1b, for:** the card's "its damage matches the proposal". If a new shot only restarted the 5 seconds, a gun firing once a second
  would get about 124% instead of 155%, less than Dwemer's 135%. Daedric's burn, the nearest effect, adds up without limit.
- **Challenge:** "burn stacks unlimitedly as Energy weapons" was said about burn only. The 39% and the 5 seconds are the session's
  numbers: the owner saw the table and did not object, which is not the same as deciding this. So 1b stays a lean.
- **The argument against is weak:** Automatics' 40% and 30% caps limit a slow and a damage multiplier, which would run away without a
  cap. Bleeding is a fixed share of damage already dealt, so adding it up cannot go over 155%.
- **Unsure of:** whether the owner wants a limit on bleeding. None is documented.

## 2. Dwemer bullets: how far the small explosion reaches

- **Settled:** it is a "small explosion" (owner). The proposal's 135% total needs the enemy that was hit to take the blast's full 25%.
- **Open:** the distance.
- **Precedents, in Doom units:** DRLA's Demolition Ammo guns, the closest match (bullets that explode): 64 on all eight, with full
  damage out to the edge. The Energy Weapons 25 splash: 64. The Energy Weapons burn explosion: 85. A rocket: 128.
- **Challenge:** does "small" with two precedents at 64 settle it? No. It points below a rocket's 128, but DRLA's number is a
  precedent, not a rule, and a distance is a balance number the player can see.

## 3. Dwemer bullets: whether the blast can hurt the player who fired

- **Precedents for yes:** rockets hurt the shooter. DRLA's Demolition Ammo explosions are set to as well (the "hurt source" flag is on
  for all eight guns; read from the code, not tested). "Nothing happens that makes no physical sense in that world" (`gamedesign.md`,
  World logic).
- **Precedents for no:** every extra blast added so far on top of a hit spares the player: the Energy Weapons splash and explosion, and
  Inpulsa's Broken Heart.
- **Challenge:** could World logic raise this to a lean? No. The owner's own skill blasts already spare the player, so it does not
  decide the matter. Could those blasts make it a lean the other way? No. They are skill perks with that exception written for each one,
  and this is ammunition.
- **Worth knowing:** the Explosives skill's cut to self-damage covers only "your explosive weapon's own shots" (`manual.md`), so as
  written it would not soften a Dwemer bullet's blast.

## Noted along the way

- **Not in a topic file:** that burn stacks without limit, and the Energy Weapons explosion rules, are in decision files and `manual.md`
  only. `gamedesign/damage.md` does not mention them.
