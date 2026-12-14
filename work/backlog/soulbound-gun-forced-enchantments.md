# Soul Bound guns: replace the forced enchantments that do nothing

Priority: very low
Feature: Gun enchantments
Section: Magic
Summary: Some souls force Potent Vs or Low Damage Vs onto a gun, where they do nothing; propose same-quality replacements. Needs the owner's yes.

**Waiting on:** the owner's yes to start. Very low priority (owner, 2026-12-03). No other blocker.

## Problem

`enchantgunskills` 02 (`agent/enchantgunskills-20261203-223505`, notes `work/notes/20261203-223505.md`) hid the gun enchantments that do nothing. Soul Bound still forces some of them onto a gun, because they come with the soul: Daedra Lord forces Potent Vs Daedra, and Daedroth, Ghost, Lich and Wraith force a Low Damage Vs. They change only the gold price.

## Owner's words

"I guess let's convert them to something else of the same quality? I don't know. Come up with a design proposal for them I guess? What is low damage vs. and can it be translated to doom."

## Do

Investigate and write a design proposal for the owner. Make no code changes.

- Explain what Potent Vs and Low Damage Vs do in Daggerfall, and how they are priced.
- Say whether either can work on a gun in Doom, for example through the mapping from Doom monsters to Daggerfall creature types.
- For each forced enchantment, propose a gun replacement of the same quality. Daggerfall treats Low Damage Vs as a drawback, so its replacement should be a drawback of the same size.

## Done when

The proposal is in `work/refinement/` with options and a lean, for the owner to choose from.
