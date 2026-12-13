# 2026-12-06: Inbox triage, batch A (14 items)

Source: `work/questions-unchecked.md` (answer pass, game designer). Item IDs in brackets. The challenge pass was run on
2026-12-06; its results are in the "Challenge" section at the end. Every verdict was kept.

## A1. Quest teleport that falls short of the destination [20261203-231855-r3-bugfix]

**Follows clearly.** The "falls short" case (travel reached the location, but Doom found no way in) is a quest teleport
that failed. Use the owner's failure message, not "The teleport falls short. You are outside your destination."
Treat the missing way in as a bug to prevent. A card should make Doom find the destination's door. Where the player
ends up meanwhile **Leans** "stay where the move left them", because a second move could also fail.
**Rests on:** owner 2026-12-04 ([details](20261204-teleport-failed-message-owner.md)): "This should never happen; if it
is a real possibility it must be prevented", message "Teleport failed. This shouldn't happen, please report a bug."
That decision replaces the 2026-12-04 triage lean on the old wording (item 10 of
[20261204-unchecked-inbox-triage](20261204-unchecked-inbox-triage.md)). Same concern as that item: the quest counting
the step as done may leave it stuck.
**Unsure:** whether the owner counts "outside the destination" as a failure or as a lesser case.

## A2. Encounter spot seeds: cell size, the out-of-view rule, rest ambushes behind doors [20261204-202150-r1-bugfix, 20261206-000012-r1-night]

**Follows clearly** (view rule). Restore Daggerfall's rule that an encounter appears out of the player's view, and keep
it seeded. The camera's facing is just one more fixed input. Candidate spots come from (cell, game minute) in a fixed
order, and the first one out of view is used. Cell sizes (25.6 m outdoors, 6.4 m and 4 x 3.2 x 4 m in dungeons) are
engineering: **decided as minor**. Dungeon rest ambushes that ignore doors **Lean** acceptable. A spot behind a closed
door is out of view, and Doom monsters open doors.
**Rests on:** `gamedesign.md` object permanence: things "don't disappear, pop out of existence, or appear from nowhere".
Owner 2026-12-04 deterministic seeds: the same result "for the same place at the same in-game time", with "fixed inputs
such as location and in-game time". The rule forbids real time and unseeded rolls, not facing. So both statements can
hold at once.
**Unsure:** whether a spot behind a locked door, which the pack cannot open, should be skipped.

## A3. Outdoor rest interruptions more frequent than Daggerfall [20261204-213815-r2/r3/r7-outdoorredo]

**Leans** keep as built. The higher rate comes from the density the owner chose. He set who interrupts (living herds
only) and added no thinning roll. Thinning would be a new rule. Raise it at the owner's planned rate play-test.
**Rests on:** owner 2026-12-04: density "fairly high: encounters fairly frequent ... unlike vanilla Daggerfall"; "keep
the current encounter rate ... the owner will play-test it". Owner 2026-12-05: "only herds that have one or more living
monster should interrupt the player".
**Unsure:** whether 88% interrupted 8-hour rests makes resting outdoors feel broken.

## A4. Town pack corpses by day [20261205-174224-r1-outdoorredo]

**Leans** corpses stay (as built). The owner's phase-out is about live packs ("We can't have packs during the day in
towns"). Corpses follow the corpse rules: they decay after 3 game days, and object permanence keeps them until then.
**Unsure:** whether the owner wants town streets free of bodies by day, for looks.

## A5. Kept pack members returning off-map, and a sight check on return [20261205-214638-r1/r2-outdoorredo]

**Follows clearly.** (1) Accept the delay. Survivors are with their herd, so while the herd's spot is off the running
map they are off it too. Bringing them back where they were left would contradict "go back to wandering with their
herd". (2) Do one sight check per member when it returns. A member in view waits, or uses another herd spot (that part
is engineering). "No sight checks" would let monsters appear in plain view.
**Rests on:** owner 2026-12-05 ([details](20261205-pack-rest-interrupt-living-owner.md)): packs "go back to wandering
with their herd (once the fight is over and they are out of sight)". Object permanence: things don't "appear from
nowhere".
**Unsure:** nothing major. The check's cost is engineering.

## A6. Quest leader stuck at its marker [20261206-000916-r1/r2-questsfull]

**Leans** (c): move the leader to the nearest spot where it fits, found with the placer's fixed ring search and
walkable from the marker. Strike (b), a smaller monster: the owner wants "a very analagous monster as the pack leader
every time" (2026-11-28). (a), leaving it stuck, goes against "quests must always be completable" (owner 2026-12-03),
because a stuck leader does not fight.
This still needs a one-line confirm. The owner's 2026-11-24 rule says the leader "fits at the origin". That cannot hold
together with a fixed leader that does not fit, and neither rule is marked as replacing the other.
**Unsure:** whether "nearest spot" can put the leader in another room, away from the quest marker.

## A7. Quest leader costing more than its pack's points [20261206-000916-r1/r2-questsfull]

**Not determined.** All three options change pack strength, which is balance. Weak lean (c), leader on top: the
followers then keep the area-level budget ("Difficulty follows area level"). Option (b) shrinks unrelated quest packs.
Quest foes already come on top of the seeded army (gamedesign.md), but no rule covers the quest pack's own budget.
**Unsure:** whether the owner wants a low-level Ancient Lich alone (a Daggerfall-like lone foe) or with followers.

## A8. Doorway shove outside doorways [20261206-004929]

**Not determined.** No rule covers shoving monsters. Weak lean: keep it to monsters inside the doorway, as built,
because a monster outside does not block the door leaf. Extending it changes gameplay, as the agent said.
**Unsure:** how often a big monster blocking a doorway traps the player.

## A9. Corpse decay never-decay list [20261206-022139-r1-corpsedecay]

**Leans** confirm the list as built. Applying the owner's rule to each type is a constrained judgment call. Metal
bodies (Terminator, Iron Atronach) and bare bone (Revenant, Skeletal Warrior, Lich, Ancient Lich) would not rot away in
3 days. A Mummy is preserved. Cyberdemon and Mancubus are mostly flesh. Weakest entries: Arachnotron and Spider
Mastermind, which are a brain in a metal chassis.
**Rests on:** owner 2026-12-04: "Enemies that do not look like they would decay (for example, completely made of
metal) last forever."
**Unsure:** whether "completely" metal rules out the two brain-in-chassis bosses.
**Replaced 2026-12-10:** the list is removed; every corpse decays (owner, 2026-12-10: "changed my mind, everything decays" ([details](20261210-ui-encounter-batch-owner.md))).

## A10. 28 graveyards with no entrance [20261205-120643-r1-bugfix]

**Leans** (b): skip these 28 when quests pick a random dungeon. Strike (a): it lets a quest send the player somewhere
it cannot be finished, against "quests must always be completable" (owner 2026-12-03). (b) keeps Daggerfall's world
unchanged. (c) adds new doors to the world that both engines must agree on. It is a player-visible difference, so the
owner confirms.
**Unsure:** whether the owner would rather open these crypts as content (option c).

## A11. Civil War "until shot" stance: any shot heard? [20261204-044238-r1-bugfix]

**Leans** hit only (current) for turning on the player. The "ignore" stance never turns on the player: "ignore you
entirely". The accepted stance is "ignore you until shot", which taken literally means until the army is shot. The
stealth rule may still wake a sleeping army on gunfire ("idle until the bar fills or the player fires a gun"), but waking
it does not change its stance.
**Rests on:** `work/notes/20261123-205402-fractal-encounter-variety.md` 5.5 (owner-accepted genome): "hunt everyone,
ignore you until shot, or ignore you entirely". The flavour line "until your first shot" is the only thing against.
**Unsure:** the flavour line could mean the owner wants gunfire to break the truce.

## A12. Monster facing at placement [20261204-044238-r1-bugfix]

**Not determined.** Facing feeds stealth ("Enemies facing the player with line of sight ... make the bar fill faster"),
so the options differ in feel and are not minor. Weak lean: keep the fixed direction seeded from each monster's id.
It is deterministic and adds no new rule.
**Unsure:** whether the owner wants guard-like placements to face doorways.

## A13. Townspeople street hours vs Daggerfall [20261204-053643]

**Leans** match Daggerfall more closely. Day people go home by the evening, and ordinary people are not out at night.
The exact hour is minor. Whether guards are out at night follows Daggerfall's own night rules.
**Rests on:** owner 2026-11-27: "People go home at night and stand there", and walking "with Daggerfall handing its
schedule to Doom". Night owls and pacers out at 23:00-03:00 go against the first rule.
**Unsure:** whether the owner likes the livelier evening streets.

## A14. Townspeople walks with no street path [20261204-053643-r2-townspeople]

**Leans** (c): do not schedule trips with no street path. Strike (b): walking through a fence or wall goes against World
logic ("nothing happens that makes no physical sense"). (a), vanish at one end and reappear at the other, is in the
owner-approved proposal. But it breaks object permanence ("don't disappear ... or appear from nowhere"), so the owner
confirms whether the approval covered this case.
**Unsure:** whether (c) leaves people who live in those yards stuck at home all day.

## Challenge (2026-12-06)

- **A1, kept Follows clearly.** Against: the owner answered the "travel refused" case, and this is a different case
  (r3, not r1). But the quest step exists to put the player inside the destination. Landing outside with no door in
  leaves the player unable to reach it, so the teleport failed at its one job. "If it is a real possibility it must be
  prevented" covers it with no stretch. The part about where the player ends up stays only a Lean.
- **A2, kept Follows clearly (view rule only).** Against: `gamedesign.md` says "Randomness uses only fixed facts about
  the place and its area level", and facing is a fact about the player. But that line sits under "Never adapt to the
  player" (smart loot, pity timers). The player's position (the cell) is already an input under the built system, so
  facing changes nothing in kind. Which encounter appears stays fixed. Only the spot within Daggerfall's range changes.
  Keeping it as built lets monsters appear in plain view, which the object permanence line strikes outright ("appear
  from nowhere"; "Small questions that follow clearly from this principle don't need the owner"). Cell size does not
  change distance (Daggerfall's ranges are kept) and is not visible, so "decided as minor" stands. Doors stay a Lean.
- **A5, kept Follows clearly.** Against: object permanence could favour returning survivors where they were left. But
  the owner chose herd return over "staying where Doom's AI left them", so bringing them back at the old spot
  contradicts him directly. "No sight checks" lets members appear in view, which object permanence strikes. Side note
  for the Manager, not part of this verdict: the source says a pack's first appearance has the same in-view problem.
- **A3, A4, A6, A9, A10, A11, A13, A14, kept Leans.** A13 is close to Follows clearly ("Daggerfall handing its schedule
  to Doom"), but the 23:00-03:00 roles may be meant as Daggerfall's night people, so it stays Leans. A6 still needs the
  one-line confirm on "fits at the origin".
- **A7, A8, A12, kept Not determined.** Each changes balance or stealth feel, and no rule covers it.
- **Folding check:** the owner decisions this rests on (teleport failure message 2026-12-04, deterministic seeds
  2026-12-04, herd return 2026-12-05) are not in any topic file in `gamedesign/`. Flagged for folding.
