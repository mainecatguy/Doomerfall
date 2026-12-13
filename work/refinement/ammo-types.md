# Each ammo material plays differently

Draft, not approved. Waiting on the owner's approval of the suggested numbers, sounds and item text, which are in
`work/notes/20261213-ammo-types-proposal.md` and are not approved unless marked (owner) there. **Model:** opus.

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

## How the numbers were settled

The owner's lines are quotes. The session's are summaries of what it told the owner. All 2026-12-13 unless dated.

**Orcish, Ebony and Mithril totals**
- Session: first draft had Mithril at 185% for shells and 175% for bullets, and Ebony Sand at 300% up close.
- Owner: "Orcish 220 Ebony 350 Mithril is very underpowered as you've proposed it"
- Session: raised Mithril to 280% and 220%, between Orcish and Ebony as its price is, and raised Daedric and Ebony bullets to stay
  above it.
- Owner, on Mithril's totals: "yes fine I guess unless you see some particular problem here let me know..."

**Ebony Sand damage and falloff**
- Owner: "Ebony is overnerfed right now as keep in mind Shelsl actually have pretty good range normally whereas Ebony Sand is a big
  range nerf so the damage increase should be corresponding like 2x so like... maybe 700% up close or something. But it has way less
  range than any other shell type."
- Session: set 700% with the damage gone at 12 m.
- Owner: "That sounds like too much damage falloff. Maybe 700% / damage falloff starts at 6m / 50% at 18m / 0% at 36m"
- Session: showed the distances in E1M1, where the far wall is 24.5 m from the start. If every grain hit, sand would still do about
  224% at that wall, against 200% for the old Ebony shells, so the range limit would hardly matter in a room that size.
- Owner: "6/12m values are good but 18m should be the indifference point between ebony sand (new ammo type) and the old ebony shells
  and beyond that it should be worse to use sand"
- Session: tried steeper falloffs, the last being 600% to 6 m, 400% at 12 m, 200% at 18 m. These were dropped for the next point.

**Ebony Sand spread**
- Owner: "But maybe instead of a hard damage falloff system we do make it actually less accurate. So whether it can do a lot of damage
  comes more down to whether you can make its cone of fire work for you."
- Owner: "Make it a lot less accurate. "A lot" being like... I dunno 4x the normal hit area for the sand. (Area, not radius) So my
  original numbers are good in the context of this becoming a less accurate cone. As is we double dipped nerfing it."
- Session: went back to 700% with the 6 / 18 / 36 m falloff, plus 4x the hit area. Break-even is 18 m on a Combat Shotgun, but the gun
  matters a lot: wide double shotguns break even at about 11 m.
- Owner: "I think naturally ebony sand would tend to be a bit better on more neutral guns and to an extent that's okay but I don't want
  to make it needlessly awful on doubles if we can change our formula a little to make it make more sense."
- Session: doubling adds about 4 degrees to a Combat Shotgun but 12 to a double. Suggested a flat 3.5 degrees on every gun instead.
- Owner: "The flat spread increase the problem is that reduces the ammo efficiency on smaller guns too much so that's an overnerf"
- Session: suggested keeping the 4x hit area but never adding more than 4.5 degrees in either direction. Tight guns get exactly 4x,
  doubles 2.2x. Every standard shotgun breaks even between 16.5 and 18.5 m, and a double lands 404% at 6 m instead of 266%.
- Owner: "yeah use the cap"

**Accuracy of slugs and penetrators**
- Owner: "Also I want fewer pellets to generally equal more accuracy (except elven double buck, it keeps its accuracy), so Slugs as an
  idea make the shotgun rather accurate."
- Session: suggested the hit area shrinks in step with the pellet count. One slug then hits a zombieman at 18 m 98% of the time from a
  Shotgun and 88% from a double, against 54% and 20% of buckshot. Warned that a Steel Slug from a double would then out-damage Mithril
  Buckshot at 18 m.
- Owner: "Uhhmmm... yes.... but...  only so much... like think about how we could do it that makes sense... because take for example the
  sawed off double shotgun. I don't THINK a sawed off shotgun would be super perfect even with a slug. So how do we handle this as a
  general case without doing it for every item."

- Session: proposed one number per shell, as a share of the gun's own spread, so a wide gun stays wide.
- Owner: "those accuracies are fine but Shotgun slug accuracy falling apart at 24m seems a bit bad, think about a change that benefits
  the shotgun as a general rule."

**Barrels**
- Owner: "because the double shotgun fires 2 barrels it still needs to fire 2 slugs when you fire its main thing. Our pellet replacement
  effect needs to not replace the barrels, for example the quad shotgun never when firing all four barrels should fire less than 4
  projectiles even if its firing slugs. I'm saying don't accidentally combine projectiles from multiple barrels as a note."
- Session: DRLA fires all barrels of the Double and Quad Shotguns in one call (14 and 40 pellets), so counting calls would combine them.

**Daedric burn**
- Session: asked whether "burning for 100% of HP" means the hit's damage or the enemy's own health.
- Owner: "Damage of the hit lol"

**Orcish shells**
- Session: asked whether they are one slug, or pellets that cause bleeding.
- Owner: "Orcish Razor Buckshot: Now buckshot, not slugs, causes bleeding"

**Lower damage at the top**
- Session: showed the full table, with Ebony Black Powder at 500% per shot, Daedric bullets at 280% and Daedric shells at 560%.
- Owner: "Okay, so now we need to probably uniformly nerf damage at the top of the scale. Ebony Black powder up to 400% Daedric up to
  220% or so Try to nerf things for how much they're passed 100% they are for Moonstone Gemini and higher accordingly and generate a
  new table. Both Shotguns and Bullets need to be nerfed."

- Owner: "Well I do want to be clear nerfing high end ammo some is the designed intention but it should also be still the best ammo."
- Owner: "Also ammo tiers don't have to completely dominate everything. It's not a problem if a lower tier specialized ammo beats a
  higher tier unspecialized ammo in the right situation."
- Session: proposed a full balanced table, with Mithril at 180% (shells) and 165% (bullets), Black Powder at 360% per shot, Daedric
  Shells at 160% hit plus 160% burn, and Daedric Bullets at 200% with penetration and fragments.
- Owner: "Adamantium extra pen make 65% damage
  Mithril take back to 140%
  Black powder take to 340
  Daedric on both slugs and bullets should do more similar things... Let's rethink that... both should peentrate and set targets on
  fire... I do think 150/150 would be good numbers"
- Owner: "also I meant shells and buleltse I'm not saying make daedric shells a slug"

- Session: noted that it had dropped the Daedric fire trail and fragments without being asked, and put both back.
- Owner: "Adamantium take to 120% but it's true +1 pen on both as well."

**Looks**
- Owner, on Silver: "I want the same color as the plasma shotgun muzzle flash and the plasma shotgun hit projectile effects for Silver
  ammo, I also want that hit effect extracted into our Wad, so that we can use it in our game if DRLA is not loaded, I do have
  permission to do that"
- Owner (2026-12-10): "Steel: Original 110%." and "Elvish: Slightly tint the red edge toward pinker, use a smaller effect (65%)"
- Session: proposed a colour for every material, with sounds such as a "rush of fire" for Daedric and an extra low boom for Black Powder.
- Owner: "Sounds you don't necessarily have the ability to do much more than maybe a few knobs - volume and pitch and maybe a little else.
  so don't prescribe anything you can't do also silver wouldn't sound "clean" Daedric would be loud and not a "rush of fire" sound. In
  general they all need to be gunshot sounds.You absolutely cannot play the sound every few shots. Another kind of conceptual problem with
  this is... some weapons we do want the very distinctive powder look. But the material a bullet is made of is not the powder its made of.
  So while silver does get plasma shotgun look we in frequent cases may lean in the direction of the original red, specifically Dwemer and
  Adamantium I guess, maybe Adamantium could somehow have orange rather than red in there to keep it varied. But we do need these to look
  like explosions."
- Session: turned most flashes back to the original red.
- Owner: "No I didn't say that many do have new colors you generalized that rule incorrectly"
- Session: only Dwemer (close to the original red) and Adamantium (orange) changed; green, teal, violet and dark red came back.
- Owner: "The rule is more... we do need them to look like things that could credibly be explosions. Anyway go ahead and record this all
  and then make renders for your proposed colors."
- Owner, on Orichalcum: "Could we try green interior dark orange edge or red edge." Session: showed nine variants; C was a green heart
  with a dark red edge.
- Owner: "C did come out fairly well, we just need to adjust the color of the backlight it produces away from red"
- Session: showed seven backlights; the flash's light adds up to a pale gold.
- Owner: "C Sum Hue Stronger, plus a tiny shade more close to full" and "let's save it as just the color for the backflash that goes with
  this weapon"
- Owner, on the flashes: "I think we should have Dwemeer look like Adamantium currently, and then come up with an entirely new graphic
  for Adamantium. Try whatever you want to propose for it."
- Session: showed normal, lance and star shapes in gold, grey and white.
- Owner: "the lance is a cool idea if you maybe just do a normal flash identify the top center of the normal flash attach point a lance to
  the top whose area is scaled by the flash but has an upper limit", then "2/3rds to white original medium thickness but less tall",
  "50% height" and "If 50 falls off a round number of px then round".
- Owner, on Dwemer: "Could we also try desaturating Dwemer to be like your "White, Steel gray" in terms of saturation level but not color",
  then "As muted as steel gray, make that change".
- Owner, on guns where the dark flashes look bad: "make this [UseLightColors] when Orichalum Ebvony or Daedric hit that they shouldn't
  paint their dark colors but instead need to match the lightness of the standard pallette".
- Owner: "plasmatic shotguns are, as energy weapons, not part of this recolor at all in any capacity, no resize no nothing right now."
- Owner, after reviewing every gun (2026-12-13): "Let's go ahead and across the board (all weapons) make the darkest color of the daedric
  weapon flashes a bit brighter." On Orichalcum for three scoped rifles: "I mean in terms of color palette, the actual WIDTH or orichalum
  flashes is fine but its the color palette that's the issue."
- Session: did both, plus the owner's tags for single guns. They are listed in the notes under "Flash tags for single guns".

Done when:
- Every shell and bullet material does its effect, damage, spread, flash and sound as approved, and a comparison table in the notes
  shows the measured damage against one enemy at 6, 12, 18 and 24 m.
- Each item has its description, and the manual covers the ammo types.

Context: `work/notes/20261213-ammo-types-proposal.md` has the full tables, the rules for skills that stack per hit, and what was tried
and ruled out. Energy and rocket ammo: `work/refinement/energy-and-rocket-ammo-penalties.md`. Quiet Moonstone and Mithril:
`work/backlog/elven-ammo-quiet.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
