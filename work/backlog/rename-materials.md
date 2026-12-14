# Rename three materials: Moonstone, Dwemer, Orichalcum

Priority: unknown
Feature: unknown
Section: Late development polish
Summary: card filled out, ready for todo if the owner decides to do it.

**Deferred to the backlog (owner, 2026-12-09):** the card is complete and can go to todo as written if the owner decides to do it; no need for it now. **Model:** opus.

## Owner's direction (2026-12-07)

Rename these materials everywhere the player sees them:
- Elven → **Moonstone**
- Dwarven → **Dwemer**
- Orcish → **Orichalcum**

Only the names change. Stats, prices, weights, drop rates, tints and colours stay as they are.

## Scope

Weapons, including Doom guns ("Moonstone Plasma Rifle") and Daggerfall's own weapons, and armour.

Every place the player sees a material name: item names in the inventory, shops, loot, quest rewards and messages,
the Info text, the HUD, look labels, the character sheet, and `manual.md`. Internal names in code and saves (enum
names, the material tint table's keys, save data) do not need to change, and old saves must keep loading. Doomerfall
data or text files that mention the old names for the player (for example quest or help text) are updated too.

## Done when

- The notes list every place a material name reaches the player and what was changed.
- Real runs show a Moonstone, a Dwemer and an Orichalcum gun named that way in the inventory, a shop and a floor look
  label, with the right tint and unchanged stats, and armour of those materials named that way in the inventory and a
  shop.
- A save made before the change loads, and its guns and armour of those materials show the new names.
- `manual.md` uses the new names.
- Play-test list: look for any leftover "Elven", "Dwarven" or "Orcish" on items.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
