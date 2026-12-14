# Player installation guide

Priority: unknown
Feature: Play installer and launcher
Section: Before initial release
Summary: Deferred until ready to send to players; card ready.

Waiting on: the project being ready to send to players (owner, 2026-11-27: "player installation needs to be deferred
until we're ready to send it to players"). Card ready.

The other Doom mods (DRLA Arsenal, DRLA Monsters, DRLAX, Colourful Hell, and so on) are not committed: players get
them themselves. Owner (2026-11-27): "The other game mods are an exception but we should have an installation
instructions md file for players."

Write an installation guide for players (a new `.md` at the repository root or beside `manual.md`): what to install
(Daggerfall game data, the Doom IWAD, each required and optional Doom mod with where to get it and which version),
where each file goes, and how to start the game. Link it from `manual.md`.

Optional mods Schism (0.97D plus its 0.1 patch) and Walpurgis (JT 1.0-A) load only through Doomerfall's patcher
(`scripts/modcompat/patch_mods.py`, run by `scripts/play/install.py`), which makes patched copies from the player's own
files. Load order (mods first, Doomerfall last; `mods/modcompat/README.md`): Walpurgis, Schism, Schism's patch, DRLA
Arsenal, DRLA Monsters, DRLA X, Doomerfall's data and pk3s, `modcompat.pk3`. The guide must list it.

Done when: following the guide on a clean folder gives a working game (checked by setting up a fresh folder from it),
and every mod Doomerfall loads is listed.

Must note (owner, 2026-12-02):
- **Walpurgis is required for lycanthropy** (werewolf and wereboar forms use its Druid attack set). Without it,
  lycanthropy is deactivated.
- **Schism is required for destruction (damage) magic**, which uses Schism's spellcaster elemental spells. Without it,
  damage magic is deactivated.
