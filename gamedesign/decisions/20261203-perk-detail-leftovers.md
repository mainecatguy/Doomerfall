## 2026-12-03: Perk details: Energy 100, Gauss, Anti-Materiel, Rifles 50 cap [skills]

Question (`work/questions/20261203-perk-detail-leftovers.md`): four perk details built one way. (1) Energy Weapons
100: the hit enemy takes the converted damage, and nearby enemies (128 units) only start burning at 40% of it, with no
instant damage. Should the burst also hurt them directly? (2) Gauss Rifle: DRLA's rail already passes every enemy at
full damage at any Rifles skill, and the build keeps that instead of the Rifles penetration rules. (3) Anti-Materiel
Rifle: one shot is six 100-damage bullets, and the +30 flat and the bonus pool apply once per shot per enemy, not per
bullet. (4) Rifles 50 bonus cap "not more than 500 over 2 s" is applied per enemy, so one shot through four enemies can
add up to 2000. Should all enemies hit by one shot share one 500?

- **Verdict:** Leans (all four).
- **Answer:**
  1. Probably as built: the explosion spreads burn only (40% of the converted value), with no instant damage to
     neighbours.
  2. Probably as built: the Gauss keeps DRLA's own full-damage rail at every skill and gets no extra Rifles penetration
     or falloff.
  3. Probably as built: once per shot per enemy, not per bullet.
  4. Probably one shared 500 per shot (and per 2 s of pool), not 500 per enemy. This is against the build and the
     agent's lean.
- **Rests on:**
  1. Card `work/queue/skillperks/done/08.opus.energy-weapons-burn.md`, "Owner's design (2026-11-26)": "The converted 40%
     now comes out as an explosion that does not hurt the player; it sets nearby enemies burning at 40% of its value,
     which is not converted at once". `work/backlog/skills-in-doom.md` calls this the "Final owner design ... replacing
     the approved Revision 2 set". The question's lean quoted Revision 2, which that final design replaced.
  2. Rifles card `work/queue/skillperks/done/10.opus.rifles-perks.md`: the perks add things ("Skill 50: +1
     penetration"; "Skill 100: true overpenetration ... Each penetration after that deals 3/4 of the one before"). No
     rule takes away a gun's own piercing. Owner on the BFG: "Why are we nerfing the BFG as it currently is if we didn't
     give it more than other weapons?" Inference: forcing the Rifles rules onto the Gauss would make it worse below 50
     and make the skill 100 perk lower its damage. A perk that makes the gun worse is not what the perks describe.
  3. Rifles card: "Rifles deal +30 flat bonus damage, added before other modifiers" and the pool: "each shot spends what
     has refilled since the last one". The six bullets are DRLA's way of building one rifle shot. Per bullet would make
     the +30 a +180 on one gun.
  4. Owner's pool text, as told to the player: "You get +100 and up to +100% damage over 2s (but not more than 500 over
     2s)", and the card: "each shot spends what has refilled since the last one". Inference: the pool is one resource
     the player spends once per shot, and the 500 bounds what it gives over 2 s. Per enemy lets one shot spend it four
     times.
- **Challenge:**
  1. The owner's first draft said the explosion deals "a fraction of that as more damage and plasma burn to nearby
     enemies", and "explosion" suggests blast damage. The final design leaves direct damage out, but does not exclude it
     in words. So not Follows clearly: Leans as built.
  2. Read literally, the skill 100 text puts falloff on any rifle shot that passes enemies, the Gauss included. The
     owner's numbers ("Gauss about 1,150" DPS, one target) do not settle it. Leans.
  3. Shotgun-style pellets each count as hits elsewhere, so per bullet is not absurd. But the Anti-Materiel is
     presented to the player as one shot, and the pool already spends once per shot. Leans.
  4. "Over 2s" could be meant per target, since cripple and damage are per enemy. The wording is player-centred, but
     not unambiguous. Leans, and the lean goes against the build, so the owner should see it.
  - Minor? None of the four. Each changes damage numbers the player feels.
  - Deferred? No. All are tuning inside built perks.
- **Topic-file check:** Energy's final design and the Rifles perks live only in cards and
  `work/backlog/skills-in-doom.md`. The index line for the Energy decision
  ([20261126-energy-weapons-owner](20261126-energy-weapons-owner.md)) still describes the Revision 2 set that the final
  design replaced. Flagged for whoever folds it.
