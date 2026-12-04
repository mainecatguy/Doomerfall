# Energy Weapons 50 to 100: burn conversion and explosions (owner, 2026-12-04)

Approved by the owner on the goal card (lane `skillperks`, 13). Replaces the 2026-11-26 50, 75 and 100 perks. The 25
perk (burn 50%, splash 20% or 10%, +15% projectile speed) is unchanged.

| Skill | Burn (share of hit damage) | Taken from the burn pool by a direct hit | Direct damage | Explosion damage |
|---|---|---|---|---|
| 50 | 100% | 20% | half (10% of the pool) | half (10% of the pool) |
| 75 | 125% | 40% | half (20% of the pool) | half (20% of the pool) |
| 100 | 150% | 40% | none | all (40% of the pool) |

- Direct damage hits the enemy that was shot and causes no burn.
- The explosion treats every enemy it catches the same, the enemy that set it off included, and sets each burning for
  40% of the explosion damage on top of the damage.
- Radius 2/3 of a rocket's (85 map units; a rocket's is 128).
- Never hurts the player, never sets off another explosion; only another direct hit converts the new burn.
- Projectiles still fly 15% faster at each of 25, 50, 75 and 100.

Built as: `DoomerfallRules.zs` (EnergyConvertBp, EnergyBurstBp = explosion share, EnergyBurstRadius, EnergyBlastBurnBp),
`DoomerfallEnergyBurn.zs`. Engineering calls: the explosion uses the same line-of-sight test from the hit enemy as the
25 splash and the old burst, has no falloff ("treats every enemy the same"), and its damage type is Fire like the
converted burn was. Explosions go off at the end of the tic they were made in, and an enemy caught by several
explosions in one tic (a BFG's rays) takes their sum in one hit and 40% of the sum as burn: the same numbers in fewer
damage events, which keeps a BFG into a dense burning pack from hitching.
