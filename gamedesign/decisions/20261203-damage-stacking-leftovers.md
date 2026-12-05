## 2026-12-03: Damage stacking leftovers: backstab, sunder, derived hits [damage]

Question (`work/questions/20261203-damage-stacking-leftovers.md`, run `20261201-181452`): under the rule that
"increased" bonuses add and "more" multiplies, (1) is Backstab (x1 at skill 0 to x5 at 100) "more" or does its
+0..+400% join the increased pool? (2) Is the Automatics 75/100 sunder (enemy takes +1%/+2% damage per hit, up to
15%/30%, from all sources) its own "more" multiplier? (3) Derived hits (Shotguns wall slam, Energy 25 splash, burn
ticks and converted burn) go through the damage step again, so material, backstab and other player modifiers apply a
second time. Keep stacking, or skip the player's bonuses on derived hits?

- **Verdict:** Follows clearly (1, 3 shares); Follows clearly, decided as minor (2); Leans (3, wall slam).
- **Answer:**
  1. Backstab stays a separate "more" multiplier (x1 to x5).
  2. Sunder stays its own multiplier on the enemy. Decided as minor: today it builds the same as "increased".
  3. Shares of a hit (the Energy 25 splash, burn, converted burn) skip the player's bonuses: they are taken from a hit
     that already carries them, so material, backstab, attributes and skill bonuses never apply twice. The Shotguns
     wall slam is not a share. It probably stays a flat 200/400 with none of the player's bonuses. The owner confirms
     the slam.
- **Rests on:**
  - `gamedesign.md`, "Damage modifiers": "Unless a rule says otherwise, percentage damage bonuses are 'increased' ... A
    modifier stated as 'more' (or 'multiplicative') multiplies separately ... This follows Path of Exile."
  - (1) Backstab card `work/queue/skillbasics/done/03.opus.backstabbing.md` (owner, 2026-11-25): "up to 5x at skill
    100". That is stated as a multiplier, not as a percentage bonus, so it is "otherwise specified". Luck's "own 5x" is
    already "more".
  - (2) Owner (automatics tuning, [decision](20261127-automatics-tuning-owner.md)): "+1% damage from all sources and
    stacking up to 30% permanently". It is a damage-taken effect on the enemy that applies to every source, including
    monster infighting, so it cannot sit in the player's own pool. In Path of Exile (the owner's model), "increased
    damage taken" pools only with other damage-taken modifiers on the target. The only other one in Doomerfall is the
    Rifles cripple bonus, which is "more" (owner, [2026-11-28](20261128-rifle-more-multipliers-owner.md)), and Exposed
    is gone. So "increased" and "more" give the same numbers today.
  - (3) Owner's Energy design (card `work/queue/skillperks/done/08.opus.energy-weapons-burn.md`): "An energy hit sets
    the enemy burning for a share of the hit's damage". The owner on splash: "Energy splash is 20% per hit"
    ([decision](20261127-energy-splash-spread-owner.md)). `damage.md`: the material bonus "multiplies with the ammo bonus
    and any other bonus", which means once. If bonuses apply again to a share of an already boosted hit, the share is no
    longer the stated share. That holds whether "the hit" means the boosted hit or the base hit, because either way the
    bonuses should count once. Merged precedent: Pistols carry-through and shrapnel and Rifles/Automatics penetration
    already use `DMG_NO_ENHANCE` for the same reason.
  - (3, slam) Owner Q&A item 14: "Shotgun numbers use 200/400 - yes", given as plain damage numbers. Inference: the slam
    is its own damage from hitting a wall, not a share of the gun's hit. Whether the gun's material (and backstab, whose
    bonus is for the opening hit per `manual.md`) should scale it is not stated.
- **Challenge:**
  - (1) The Rifles case shows "multiply or not" was asked rather than assumed. But there the owner's figures were
    percentages ("+100%", "2% per 1%"). Backstab was given as "5x", the rule's own "multiplicative" phrasing. Kept.
  - (2) Could sunder be read as an "increased" bonus that joins the attacker's pool on the player's hits? That treats
    a debuff on the target as a bonus on the attacker. It would also make sunder behave differently for player and
    monster damage, though the owner said "from all sources". Not supported. The verdict rests on the two options building
    the same thing today. If an "increased damage taken" effect is ever added, revisit. Kept as minor.
  - (3) The owner likes big numbers ("We don't balance to make the game boring"). But stacking here is a double count
    from code structure, not a designed bonus, and it moves the owner's stated shares. Kept for shares. For the slam,
    applying material once is a real balance choice (180 to 640 instead of 200/400), so it stays Leans.
  - Deferred? No. It is one place (`DoomerfallDamagePool` and the derived-hit flags), not a new system.
- **Topic-file check:** the increased/more rule and material rules are in `gamedesign.md` and `damage.md`. Backstab's
  5x, the Automatics sunder and the Energy burn/splash shares are only in cards, `work/backlog/skills-in-doom.md` and
  decision files, not in a topic file. Flagged.
