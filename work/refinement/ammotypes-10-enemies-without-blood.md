# Enemies without blood don't bleed

Priority: medium
Feature: Ammo and ammo tiers
Order: 10
Summary: skeletons, machines and the like take no bleeding damage.

Draft, not approved. Model: opus. Lane: `ammotypes` 10.

**Runs after:** the monster viewer session's nobleed tag, merged: the owner agrees there which enemies get it (owner, 2026-12-14). Also after `ammotypes` 04, merged. It builds the bleeding, with Orichalcum shells already at 100% hit and 100% bleeding.

Owner's words (2026-12-14; "orcish" is now named Orichalcum):

> "Enemies without blood, like skeletons and machines, don't bleed" Uhh Jeeze if we're going to do this backlog it raise orcish damage to 100% / 100% and then we eventually take a look at it but yeah fine I guess. Take it to refinement as I guess medium priority okay

Done when:
- Enemies with the nobleed tag take the hit but no bleeding. Every other enemy still bleeds.
- The item text and `manual.md` say so.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
