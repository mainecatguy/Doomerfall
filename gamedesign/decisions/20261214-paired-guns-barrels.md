# 2026-12-14: Do guns held two at a time count as two barrels for the shell and bullet ammo rules?

Game designer, answer pass then challenge pass. This is the final verdict after the challenge. It is a **designer verdict, not an owner
decision**. Source: run 20261213-221701-r1-ammotypes. Cards it affects: `work/queue/ammotypes/held/02.opus.shells.md` and
`03.opus.bullets.md`.

**Verdict: Follows clearly.** The challenge kept the answer and corrected two details (below).

## Answer

Each gun counts on its own, with its own barrels. Shots from the two hands are never combined.

| Gun | Barrels | One shot |
|---|---|---|
| Anti-Freak Jackal with Hellsing ARMS Casull | 1 in each gun | Each hand fires 1 bullet, so each follows the bullet table: 2 Gemini bullets or 5 Small Gauge pellets per hand |
| Marathon Shotguns (WSTE-M5) | 2 in each gun | Each gun fires 2 shells: 2 Steel Slugs or 4 Centurion Slugs. If both guns fire, 4 or 8 |
| Grammaton Cleric Beretta | 1 | Not a pair: one pistol in one hand. Each normal bullet it fires follows the bullet table |

The total damage in the tables doesn't change: a Marathon gun's 2 Steel Slugs each carry half of that gun's blast, at 120%.

## What it rests on

- Owner: "don't accidentally combine projectiles from multiple barrels" (`work/notes/20261213-ammo-types-owner-words.md`, Barrels).
- Owner: "if a player does fire a quad shotgun in the way that does the 4 ammo, if they have slugs loaded, they should (assuming they have
  4 slugs) fire the 4 slugs... it behaves like the real object" (card 02).
- **Inference:** if barrels of one gun are never combined, two separate guns can't be either. Two shells used means two slugs, which is
  the owner's quad shotgun example with a smaller number.

Read in DRLA's code (`actors/weapons/unique/`), not tested in play:

- **Marathon Shotguns:** each gun uses 2 shells per shot, and each hand has its own loaded shells and firing states. With the Sniper mod, each
  gun already fires 2 slugs, one to each side.
- **Jackal and Casull:** separate magazines and firing states, one projectile per shot from each.
- **Beretta:** one magazine, no left or right firing states, and its sprites show one pistol.

## Challenge

- **Is the Marathon count a stretch, since the owner never named that gun?** No. The owner's example ties the slugs to the shells used. One slug
  for two shells would break both the example and "never combine barrels".
- **Is the Beretta really a pair?** An older card (`work/queue/weapontypes/done/04.opus.beretta-pistol-and-automatic.md`) calls it "dual
  pistols". The sprites and code show one pistol. The owner's "Dual tag" there meant the Pistol and Automatic skills.
- **Corrected: count bullets, not rounds.** The answer pass said to count the rounds used. With the Sniper mod's burst that is the same, 3 and
  3. With DRLA's Shellshock perk the burst fires 4 bullets for 3 rounds, so counting rounds would lose one. Apply the table to each
  normal bullet.
- **Corrected: this doesn't settle flat skill bonuses.** Card 03 counts the Pistols bonus once per shot and the Automatics bonus once per
  round fired. "Count 3" for the Sniper burst is about projectiles only.
- **New system or ripple effects?** None.

## Noted along the way

- Both hands are one weapon in DRLA's code and can fire in the same tic. Grouping pellets by "same gun, same tic", as the run suggested, would
  merge them, so the hand has to be part of the grouping.
- The owner's barrel rule is not in a topic file. It is only in card 02 and the owner-words note.
- Not covered: DRLA's other paired guns, such as the Dual Uzis.
