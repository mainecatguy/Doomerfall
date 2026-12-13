# Much more shop ammo, through shop lots

> **Closed, 2026-12-12.** The owner accepted the merged version as it is: "the way it was done is fine for now". They added that this is
> "accepting the current commit without that being a game design commitment as to whether it was the right or wrong
> decision". It is not a design rule.

> **Sent back** by the manager, 2026-12-12, for one open point. The rest is merged into integration (branch `agent/storeammo-20261212-111857`, notes `work/notes/20261212-111857.md`).
>
> Merged: ammo comes through shop lots, with material themes, specialties of 300 to 2000, about 200 of each basic kind at general stores, grab bags of 30 to 50 at other shops, and quality shaping amount and rarity.
>
> Not met: "significantly more ammo overall". Over 3,581 surveyed shops the total is 2.28 million bullets' worth against 2.58 million before (12% less). General stores are half of all shops, and they went from about 300 to about 200 of each kind, as the card asks.
>
> Needs the owner: how general stores, or shops as a whole, should carry more. In a trial, 1 or 2 cheap Steel or Silver lots at every general store gave 40% more overall. The verifier rejected that because the card does not ask for it, so it was removed. Question: `work/questions-unchecked.md`, 20261212-111857-r3.

Approved by the owner, 2026-12-10. **Priority:** high. **Model:** opus.

Owner's words (2026-12-10): "Shop ammo amounts should be greatly increased at appropriate shops (say 300 all the way up
to 2000 in extreme cases for bullets and rescale appropriately for other types, also, this would be of only a few types,
so for example they would have maybe a big stock of Dwemer shotgun shells but then a normal amount (200) of dwemer
bullets, dwemer energy cells and dwemer rockets or something if we gave an example of a shop that had a dwarven themed
lot of ammo), inappropriate shops should have small amounts (say 30-50, general stores should have medium amounts (say
200) and they should appear at more shops also shops should specialize in some variety of ammo they carry extra of.
Maybe a shop has a ton of Dwemer Bullets or something. The shops have a lot system so this would need to be in lot
systems but most shops should get a few types of ammo and specialized shops get lots this should result in
significantly more ammo overall also basic types of ammo of at least 2 types should be findable at a shop devoted to
weaponsmithing. Quality should also be a factor in both quantity and rarity of the ammo in the lots."

## Rules

Amounts are for bullets; scale other ammo types to match (by Doom's pickup amounts per type).

- **Ammo shops** (weaponsmiths and other appropriate shops): 300 up to 2000 in extreme cases, but only for one or a
  few specialty types. Their other types are around 200. Example: a Dwemer-themed lot has a big stock of Dwemer shells
  and about 200 each of Dwemer bullets, cells and rockets.
- **General stores:** about 200, down from the 300 `storeammo` 01 built. They are far more likely to carry basic ammo
  types than weaponsmiths or armourers.
- **Weaponsmiths and armourers** specialise: more of the time they carry only rare, expensive ammo. So general stores
  are cheap and basic, specialists are pricier and rarer.
- **Inappropriate shops:** 30–50, a random grab bag of types.
- **More shops carry ammo.** Most shops get a few types; specialised shops get many.
- **Specialties:** a shop may specialise in one ammo kind it carries extra of (for example a ton of Dwemer bullets).
- **Weaponsmiths** always have at least 2 basic ammo types.
- **Shop quality** raises both the amount and the rarity of the ammo in its lots.
- Ammo comes through the shop lot system (`DoomerfallShopLots.cs`), not a separate stock path. Ammo stays outside the
  stock limit (owner, 2026-11-27).
- The result is significantly more ammo for sale overall.

Done when:
- A seeded survey of shops in a few towns lists ammo per shop (type, material, amount) by shop type and quality, and it
  matches the rules above. The numbers go in the notes.
- A real run shows a weaponsmith with a big specialty stock and a general store with about 200 of basic types.

Context: `work/queue/storeammo/done/01.opus.general-stores-sell-ammo.md` (what shops do today), `DoomerfallShopLots.cs`, `DoomerfallShopAmmo.cs`, `DoomerfallAmmoTiers.cs`,
`gamedesign/decisions/20261126-shop-proposal-owner.md`, `gamedesign/decisions/20261127-shop-stock-numbers-owner.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
