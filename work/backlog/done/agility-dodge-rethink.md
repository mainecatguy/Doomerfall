# Rethink dodging with Agility

Priority: unknown
Feature: Hit points and damage taken; Attributes
Section: Before initial release
Closed: 2026-12-15, closed by the owner in FlowCards
Summary: Status checked 2026-12-15: the dodge is already gone; Agility now boosts gun damage and handling. Probably closeable; the owner decides.

Waiting on: owner design.

Owner (2026-11-27, sheet item 10): "I think we need to rethink this whole system take a backlog item to rethink dodging
with agility it probably shouldn't be in the game in its current form". Agility gives up to 15% evasion today
(`attributes` 02). Related: the Dodging skill item (`dodging-skill`).

**Status (checked 2026-12-15, at the owner's request: "what is the status of agility dispatch an agent to check").**
The 15% evasion no longer exists. The owner's attribute rework removed it ("the dodge chance is removed",
`gamedesign/decisions/20261127-attribute-rework-owner.md`), and `attributes` 08 built that (commit fb86f2f6). Agility today:
- every gun does -10% damage at Agility 0, normal at 50, +10% at 100; rifles and pistols get a second -10% to +10% on top;
- reloads and weapon switches get up to 40% faster at Agility 100;
- no dodge: the manual says "Agility does not let you dodge."

Still open: whether the game should have any dodge at all, and what happens to the Dodging skill (`dodging-skill.md`,
"Dodging is a mess... may be removed", owner 2026-11-26). Not checked: leftover dead dodge code, and whether the Dodging
skill still rises on the character sheet. Code: `DoomerfallRules.zs` (`AgilityGunBp`, `AgilityHandlingBonus`),
`DoomerfallAgility.zs`.
