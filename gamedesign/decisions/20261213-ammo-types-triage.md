# 2026-12-13: Ammo types by material: open points

Game designer, answer pass then challenge pass. These are the final verdicts after the challenge. They are **designer verdicts, not
owner decisions**. The owner can overrule any of them.

Sources: the owner's words in `work/notes/20261213-ammo-types-owner-words.md`; the numbers in
`work/notes/20261213-ammo-types-proposal.md`, where only lines marked **(owner)** are the owner's.

| Item | Final verdict | Changed by the challenge? |
|---|---|---|
| A1 Daedric fire trail: length and damage | Not determined | No |
| A2 Adamantium's second enemy | Leans: full damage | No, but the case is weaker than the answer pass said |
| A3 Daedric keeps Silver's enemy bonus | Leans: yes | Yes, was Not determined |
| A4 Black Powder's heavy dark smoke | Not determined | No |
| A5 Plasma sets off a Daedric burn | Follows clearly: yes | Yes, was Leans |
| A6a Pistols' 100-damage bonus | Follows clearly: once per shot, always exactly 100 | Clarified |
| A6b Automatics' +25 and +7 | Follows clearly: once per bullet fired | No |
| A6c Automatics' slow and extra damage taken | Follows clearly: every hit counts | Yes, was Leans |
| A6d Speed-based perks with Black Powder | Follows clearly: the gun's normal speed | No |

## A1. Daedric's fire trail: how long, how much damage

**Answered by the owner the same day: no fire trail for now.** See `20261213-daedric-burn-owner.md`.

- **Verdict:** Not determined. Goes to the owner.
- **Settled:** Daedric Shells leave "a fire trail". The enemy's own burn is 150% of the hit.
- **Open:** how long the trail lasts, whether it hurts anyone and how much, whether it hurts the player, and whether Daedric Bullets
  leave one too. Only the shells have it now. The owner later said both "should do more similar things".
- **Challenge:** can "this fire doesn't damage the player" (owner, 2026-11-26) settle the player part? No. It was said about burning
  enemies, not fire on the ground. DRLA's own ground fire is a precedent, not a rule.

## A2. Adamantium's second enemy: full damage or 65%

- **Verdict:** Leans: full damage, for shells and bullets. One-line confirm from the owner.
- **For:** "Adamantium take to 120% but it's true +1 pen on both as well" came after "Adamantium extra pen make 65% damage". The "but"
  reads as a trade for the lower total. The Automatics card defines +1 penetration as "with full damage"
  (`work/queue/skillperks/done/09.opus.automatics-bands-and-tuning.md`). The session then told the owner it read this as "the second
  enemy taking full damage, replacing the 65%", and the owner went on without objecting.
- **Challenge:** "true" has another natural meaning. The first design was a "**Chance** to penetrate on the buckshot", so "true +1 pen
  on both" can mean "always, on shells as well as bullets". Read that way it does not conflict with the 65%, and both would apply.
  Silence is not approval. So this cannot be Follows clearly. It stays a lean because the owner saw the plain reading in words.

## A3. Does Daedric ammo still get Silver's enemy bonus

- **Verdict:** Leans: yes. Goes to the owner together with the size of Silver's bonus and its list of enemies.
- **For:** "Silver's bonus against certain enemy types (Daedric gets it too)" stands under "The owner's decisions (2026-11-24)" in
  `work/queue/ammotiers/done/04.opus.ammo-material-tiers.md`. The owner never withdrew it, and 150/150 does not contradict it. Statements
  that can all be true together all apply (owner, 2026-12-03).
- **Challenge:** Not determined was too cautious. Daedric missing the bonus in the new list says little, because Silver's own entry was
  taken out of that list and sent to the Product Owner. But the November line is a summary, not a quote, and the new effects were
  offered "instead of Damage Bonuses". So it is a lean and no more.

## A4. Black Powder's heavy dark smoke

- **Verdict:** Not determined. It belongs with the gun smoke questions (`work/backlog/world-gun-smoke.md`), which already ask whether
  ammo drives smoke. `ammotypes-06` does not mention smoke and need not wait for this.
- **Challenge:** does the name "Black Powder" imply smoke? It is suggestive, and "some weapons we do want the very distinctive powder
  look". But that was about weapons, and the same message warns that "the material a bullet is made of is not the powder its made of".
  It is a visible look the owner never asked for.

## A5. Can plasma set off a burn from Daedric ammo

- **Verdict:** Follows clearly: yes. There is one burn pool per enemy, and Energy Weapons 50 and up converts it whatever lit it.
- **Rests on:**
  - Owner, 2026-12-04: "20% of **burn pool** converted to direct damage, 20% of burn pool converted to an explosion"
    ([20261204-energy-conversion-split-owner](20261204-energy-conversion-split-owner.md)).
  - Card 07 asked for "a general way for enemies to burn", and card 08 says "all burn stacks without limit".
  - It is already so in the game: the Heavy Rifle, a bullet gun, lights the same pool (`DoomerfallHeavyRifle.zs`), and
    `DoomerfallEnergyBurn.zs` converts that pool without asking what lit it.
  - `gamedesign.md`, Systemic cause and effect: systems "are allowed to interact with each other".
- **Challenge:** the owner's first words (2026-11-26) said "plasma burn", which could mean only plasma's own. The later words that
  replaced that perk say "burn pool". Is it too strong? On the enemy hit, converting takes the damage out of the burn still to come, so
  it lands sooner and is not added on top. What is extra is the explosion on the enemies nearby, as with plasma's own burn. Keeping the
  two apart would need a second kind of burn that no document has. Raised from Leans. Goes on the play-test list for balance.

## A6. Many hits from one shot, and speed-based perks

**a. Pistols' 100-damage bonus: once per shot (Follows clearly).**
- **Rests on:** it is "flat and added to the shot's damage", "Every shot spends the skill 100 bonus pool, hit or miss"
  (`work/queue/skillperks/done/05.opus.rifles-and-pistols.md`). Built so: the first hit takes it all.
- **Challenge:** "once per shot" alone could be built wrong. The bonus "is always just 100" (`manual.md`), so the ammo's share per hit
  (65% for Gemini, 37% for Small Gauge) and its damage bonus must not change it.

**b. Automatics' +25 and +7: once per bullet fired (Follows clearly).** Not once per pellet or double hit, and not once per shot.
- **Rests on:** "+25 damage per bullet", "added to each bullet's base damage before percentage bonuses" (card 09).
- The bonus joins the bullet's damage first, then the ammo splits the total. Gemini's two hits share one +25, and so do Small Gauge's
  five pellets. A gun that fires several real bullets at once gets it on each.
- **Challenge:** the Anti-Materiel Rifle counts its six bullets once ("I said per shot", owner, 2026-12-04). That is a Rifles rule for
  one gun whose six bullets are one shot. It does not change Automatics' "per bullet". Kept.

**c. Automatics' slow and extra damage taken: every hit counts (Follows clearly).** This goes against the proposal's rule 2.
- **Rests on:** owner: "5% **per hit** up to 40%"; card 09: "+2% per hit". Gemini Rounds are "2x **hits** on a single bullet" (owner).
  Both can be true together, so both apply. The game already counts each hit.
- **Challenge:** "per hit" was said before ammo that hits several times, and the effect is real: at Automatics 100 with every pellet
  landing, Small Gauge reaches the 40% slow in 2 shots instead of 8, and the 30% extra damage in 3 instead of 15. But the caps stay, and
  an automatic gun fires those shots within a second or two anyway, so it creates no clear problem. "Once per shot" is only the
  session's proposal, and the record of the talk does not show the owner being told it. Raised from Leans. Goes on the play-test list.

**d. Speed-based perks use the gun's normal speed with Black Powder (Follows clearly).**
- **Rests on:** Pistols 25 and 75 use DRLA's Scout value, one fixed value per gun (or fire mode): "AS THE DRLA scout's x3-x8 damage
  multiplier" (owner). Automatics' speed groups are "inherent to weapons" (owner), by "base tics between shots".
- **Challenge:** bonuses that refill over real time (Pistols 50, Rifles 50) do refill more between slower shots. They are not speed
  measures, so nothing changes for them. Kept.

## Noted along the way

- **Burst bonus with the trigger held:** `CountShot` in `DoomerfallAutomatics.zs` starts a new burst after more than 10 tics without a
  shot, even with the trigger held. With Black Powder, a gun with 6 or more tics between shots would get the +30% burst bonus on every
  shot. `manual.md` says you must let go of the trigger. Read from the code in both passes, not tested.
- **Not in a topic file:** the Pistols, Automatics and Energy Weapons rules used here are only in cards, decision files and `manual.md`.
  `gamedesign/damage.md` still says the ammo bonuses "are still being decided".
