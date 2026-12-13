# Each ammo material plays differently

Draft, not approved. Waiting on the owner: the open questions below, then approval of the suggested numbers, sounds and item text in
`work/notes/20261213-ammo-types-proposal.md`. **Model:** opus.

Each material of shell and bullet gets its own effect, flash, sound and description, instead of only a damage bonus.

## Owner's words

Owner (2026-12-13):

> I'm thinking, instead of Damage Bonuses we do something like:
>
> Shells:
> Steel becomes Slugs (all damage on pellets the player would get concentrated into a slug)
> Dwemer Centurion Slugs (all damage on pellets the player would get converted to 2 slugs)
> [Silver: see `work/refinement/silver-ammo-enemy-bonus.md`]
> Elven Fine Buck: 2x buck, 60% damage, smaller hit effect
> Mithril: Standard buckshot hit effect, high damage.
> Ebony Sand: I'm thinking finegrained, behaves more like shooting something with sand, limited range but very high damage. So acts as
> a pellet multiplier by like 10x but with a different hit effect that is like sand and big damage falloff and reduced damage per
> pellet (but still very big up close damage).
> Orcish Razor Slugs - Cause bleeding effect.
> Adamantium Penetrators- Chance to penetrate on the buckshot, half as many shots, more damage per shot
> Daedric - hits for full shotgun blast, leaves a fire trail and causes burning for 100% of HP
>
> Increasing price tiers or material quality tiers are still elevations in overall performance. Also perhaps revisit your color
> proposals if they change at all given these effects
>
> We also will need the items to be described
>
> Bullets:
>
> Steel: more damage and flash
> Elven Gemini Rounds: 2x hits on a single bullet (doesn't flash multiple times), smaller flash
> Dwemer Frag Ammo: Fragments (per Pistol Skill effect), additive to pistol skill effect if you have it though, small explosion
> Adamantium: +1 Pen
> Orcish Small Gauge: Converts the pistol ammo to a small shell, much less accurate, even more damage to compensate.
> Ebony Black Powder: Doubles the frame delay on any weapon firing it. GReatly increased damage on top of its innate damage. +1 Pen.
> Mithril: Normal but does get a damage bonus and a significant weight reduction.
> Daedric: Penetrates and Fragments
>
> Additionally these should alter the sound effect. For example, black powder should sound a bit deeper, with the base amplified,
> and/or slower. Most should be smaller alterations with raises or lowering the pitch.

"Elven" ammo is now named Moonstone. In the same message: "Silver is 85%" (flash size) and "Dwemer is a very hot one with noticeable
recoil."

Further clarification (all 2026-12-13 unless dated):

- Shell damage: "Orcish 220 Ebony 350 Mithril is very underpowered as you've proposed it". Ebony was changed again, below.
- Ebony Sand damage: "keep in mind Shelsl actually have pretty good range normally whereas Ebony Sand is a big range nerf so the
  damage increase should be corresponding like 2x so like... maybe 700% up close or something. But it has way less range than any
  other shell type." Then: "Maybe 700% / damage falloff starts at 6m / 50% at 18m / 0% at 36m".
- Ebony Sand range: "18m should be the indifference point between ebony sand (new ammo type) and the old ebony shells and beyond that
  it should be worse to use sand".
- Ebony Sand spread: "Make it a lot less accurate. "A lot" being like... I dunno 4x the normal hit area for the sand. (Area, not
  radius) So my original numbers are good in the context of this becoming a less accurate cone."
- Double shotguns: "naturally ebony sand would tend to be a bit better on more neutral guns and to an extent that's okay but I don't
  want to make it needlessly awful on doubles". Proposed to the owner: keep the 4x hit area, but never add more than 4.5 degrees of
  spread in either direction. Answer: "yeah use the cap".
- Accuracy: "I want fewer pellets to generally equal more accuracy (except elven double buck, it keeps its accuracy), so Slugs as an
  idea make the shotgun rather accurate."
- Silver's look: "I want the same color as the plasma shotgun muzzle flash and the plasma shotgun hit projectile effects for Silver
  ammo, I also want that hit effect extracted into our Wad, so that we can use it in our game if DRLA is not loaded, I do have
  permission to do that".
- Flash sizes and colours (2026-12-10): "Steel: Original 110%." "Elvish: Slightly tint the red edge toward pinker, use a smaller effect
  (65%)".

## Still open

- Daedric Shells: is the burn 100% of the damage the hit did, or 100% of the enemy's own health? And is the "full shotgun blast" one
  accurate slug, or normal buckshot added together?
- Orcish Razor Slugs: one slug, or pellets that cause bleeding?
- Dwemer Centurion Slugs: do the two slugs share the blast, or does each carry a full one?
- Are Mithril's new totals right, 280% for shells and 220% for bullets?
- How much tighter fewer pellets make the spread. Suggested: half the pellets means half the hit area.

Done when:
- Every shell and bullet material does its effect, damage, spread, flash and sound as approved, and a comparison table in the notes
  shows the measured damage against one enemy at 6, 12, 18 and 24 m.
- Ebony Sand breaks even with the old Ebony shells (+100%) at about 18 m on the standard shotguns, doubles included.
- Each item has its description, and the manual covers the ammo types.

Context: `work/notes/20261213-ammo-types-proposal.md` has the full tables, the rules for skills that stack per hit, and what was tried
and ruled out. Energy and rocket ammo: `work/refinement/energy-and-rocket-ammo-penalties.md`. Quiet Moonstone and Mithril:
`work/backlog/elven-ammo-quiet.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
