# Follow-ups from the owner's answers (2026-12-01)

Approved by the owner, 2026-12-02; sent to the Manager. Each is a small change on a branch that is already built and verified; the Manager adds
it as a "Continue" note on that card. Recorded in
`gamedesign/decisions/20261201-quest-standins-entry-outdoor-int-owner.md`.

## 1. `questsbasic` 03: messages for the stand-ins
- When a calmed quest foe vanishes, show at the top of the screen: "The foe surrenders and leaves." (owner's words)
- When a quest teleports the player, show a short message too, for example "You are transported." (product owner's
  wording; the owner said yes to a message).
Done when: both messages appear once each in the existing paired tests.

## 2. `questsbasic` 04: quest items from outdoor ambushes
Owner: "No, just have the captain of the pack drop it like all other item drops work. Don't duplicate the quest items."
- Instead of giving the item to the player when the ambush spawns, the pack's leader carries it and drops it on death,
  the way every other drop works.
- One copy only: once the item exists (carried, dropped or taken), later waves of the same ambush do not bring another.
Done when: `C0B10Y07`'s road ambush drops the item from the leader once, and a second wave brings no copy.

## 3. `entryroom` 01: quest foes in the entry zone
Owner: "in the rare case there are quest enemies there leave them alone... but also try not to put them at the
entrance if you can I guess, but it's not a big deal, this is a nice to have not a hard req."
- Quest foes and their packs are never cut by the entry zone.
- Nice to have, only if simple: prefer quest pack spots outside the entry zone.
- Tiny dungeons keep the cap and a smaller army (not answered by the owner; the product owner's lean).
Done when: a dungeon with a quest foe marker in the entry zone keeps that pack whole.

## 4. `outdoorpacks` 01: no change
Accepted as built: packs vanish on a map cell change, and the dungeon/wilderness boundary is not perfect. Packs coming
back from position and time is backlog (`work/backlog/outdoor-packs-procedural-return.md`).

## 5. `attributes` 09: explain the multiplier, show base damage
Owner: do not show boosted damage; "just explain on the intelligence description that it's a multiplier and the
enchantment shows base damage... be concise I mean not terse."
- Item maker and item info keep showing base enchantment damage.
- The Intelligence and Personality descriptions get one clear sentence, for example: "Multiplies the damage of gun
  enchantments (shown at base value)." (product owner's wording; the agent may improve it).
Done when: both descriptions show the sentence and the item info still shows base damage.
