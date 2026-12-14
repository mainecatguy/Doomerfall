# Artifact guns

Priority: unknown
Feature: Artifact guns and new gun styles
Section: Magic
Summary: Propose thematic daedric gun variants for Daggerfall's artifacts (owner, 2026-12-12).

Waiting on: owner to pick it up (no priority given yet). The work is a proposal for the owner, not a build.

Put to the owner (2026-12-12): "**Artifacts turned into guns:** Mehrunes' Razor and the Wabbajack become legendary guns,
but their special powers do nothing."

Owner (2026-12-12): "artifacts turned into guns take a backlog item to propose thematic daedric variants of guns for
artifacts in the game so that they're given some kind of proper treatment but they do all become guns. the guns they
become should be good although not the most overpowered guns in the game and also sorta a loose match for what kind of
weapon they were originally so like maybe mehrunes razor is some kinda pistol or pdw since it was dagger"

## Background (facts, not from the owner)

- Daggerfall's weapon and shield artifacts: Mehrunes' Razor, Mace of Molag Bal, Wabbajack, Volendrung, Auriel's Bow,
  Chrysamere, Staff of Magnus, Ebony Blade, Auriel's Shield, Spell Breaker. The Skull of Corruption and Sanguine Rose
  also act on enemies (see `friendly-monster-artifacts.md`).
- Today (`weaponloot` 01) they become legendary Doom guns and keep their name, material, enchantment records and artifact
  flag. Daggerfall's artifact powers do not run on the gun.
- Code: `DoomerfallWeaponLoot.KeepIdentity`, `DoomerfallQuestRewards.GunFor`, `DoomerfallGunEnchants`.
- Related: `magic-strike-artifacts.md` (powers that act on a hit). `auriels-shield-ring.md` and `spellbreaker-ring.md`
  planned those two shields as rings; that is older than this answer.
