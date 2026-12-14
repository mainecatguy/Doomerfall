# How fast damage spells can be cast

Priority: low
Feature: Casting spells
Section: Magic
Summary: Only the cast animation limits casting today.

**Low priority.** Owner (2026-12-13): "Disregard this question for now. [...] Backlog, low priority." Do not ask the owner
about this unless they bring it up.

**Situation.** Damage spells cost 1/500 of Daggerfall's magicka, so magicka never limits casting. Only the 0.28 s cast
animation does, about 3.5 casts a second. At that rate a level 20 Ice Bolt does about 820 damage a second to one target
(Plasma Rifle 430-727) and Gods' Fire about 2,370 (BFG 1,900-2,700).

**Why it matters.** It decides whether single-target spells replace guns.

**Leaning.** About 0.6 s per touch or bolt spell and 0.9 s per area spell: bolts stay just under a gun of the same tier,
area spells still clear packs.

**Looked in.** The 2026-12-03 damage formula and scaling decisions (high area damage is intended; no cast rate).
