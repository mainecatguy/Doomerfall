# Use on outdoor faction NPCs does nothing (witches' covens unusable)

Priority: high
Feature: unknown
Closed: 2026-12-13, fixed: oversightfix 04, work/notes/20261212-124212-oversightfix.md
Summary: Verdict: needs a fix card.

Sources: 20261205-004426-r1-bugfix, 20261205-120643-r1-bugfix. Card: 14.opus.coven-doors.md.

**What is wrong:** Outdoor Daggerfall NPCs drawn in Doom cannot be talked to.

**Evidence:** Paired test `tools/coven_doors/coven_site.py` on group 9132 (Tamarilyn Coven, batch35-stage, map pixel 786,210). Doom showed 8 NPCs and the player pressed Use 48 units from each. Daggerfall answered `talk: use 1 on c339f50b9a10577b ...: none, status 2` (NPC_USE_GONE), and with `-dfnpcreport` listed 0 live layout NPCs the whole run. Details in `work/notes/20261205-004426.md`. Outdoor NPC Use was never tested before (`work/notes/20261123-225143-info.md`).

**Could break:** Witches' guild quests and coven services at all 14 covens, and probably every outdoor static NPC that carries an id.

**Confidence:** High that it fails, medium on the cause (suspected: `DoomerfallNpcs.IdOf` returns 0 for exterior NPCs, or those NPCs are inactive).
