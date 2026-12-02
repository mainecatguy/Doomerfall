# Todo

Work that is ready to do automatically, in priority order. Every item here is approved by the owner, needs no owner input, and depends only on finished work or earlier items in this list. Anything else stays in `work/backlog.md`.

Merged work is recorded in `CHANGELOG.md`, not here. Items waiting on owner input go to `work/refinement/` with a
"Sent back" note, unless they block an urgent item (owner, 2026-11-27).

## Loop rules

- Take the first item only. Never take work from `work/backlog.md`.
- If an item turns out to need owner input, send it back to `work/refinement/` with a "Sent back" note saying what it is waiting on, and continue with the next item that does not depend on it.
- When an item is merged, remove it from this file; `CHANGELOG.md` records it.
- Stop if weekly plan usage reaches 95%, extra usage becomes enabled, two runs in a row fail to make verified progress, or the right next step is unclear. Stopping is an acceptable result.
- Do not merge to `main`, push, or make owner-level design choices.

## Ready

integration b1753b66 (batch 21, 2026-12-01, includes batch 20 and skillsnow) is staged at review\batch21-stage; play still
runs 7eecc0ce until the owner says the game is closed and approves the copy.

**BUG FIX ONLY until Wednesday 2026-12-02 (owner, 2026-11-28: "after these lanes complete we are going to bug fix only
mode. Only critical bug fixes until wednesday when our limits reset").** Start only critical bug cards. Lanes running
when this was said may finish; do not continue them if they stop short unless they are critical bug fixes. Everything
else waits. Exception (owner, 2026-11-28): `questsbasic` 01 and 02.
After batch 21: `outdoorpacks` 01 started from the pre-merge quest branch; its merge must follow batch 21's ledger renames
(`QuestAmbush`, `questAmbushes`, DFB_MONSTER_GONE 4, DFB_KIND_MONSTER_HURT 59). Check new bridge kinds against 59.

Running (owner, 2026-12-01: "pick up and resume 4 lanes"): `outdoorpacks` 01
(lane-quiet, from the quest stand-ins branch), `damagestacking` 01 (DoomDaggerfall-loop), `questsbasic` 04 (lane-items, from verify/batch21), `entryroom`
01 (lane-dungeon). Owner, 2026-12-01: "Keep 4 lanes going".

### Top priority (owner, 2026-11-28)

- `maploot` 01: report done on `agent/maploot-20261128-203334` (work/notes/20261128-maploot-report.md); waiting for the
  owner to judge the rates.



- `questsbasic` 04 (`work/queue/questsbasic/04.opus.sweep-for-stuck-quests.md`), approved by the owner, 2026-12-01, high
  priority: sweep every quest for anything still stuck.
- `entryroom` 01 (`work/queue/entryroom/01.opus.safe-dungeon-entrance.md`), approved by the owner, 2026-12-01: little or no
  enemy near a dungeon's way in.
- `outdoorpacks` 01 (`work/queue/outdoorpacks/01.opus.outdoor-monster-packs.md`), approved by the owner, 2026-12-01: outdoor
  monster packs from the mook system (quest ambushes and outdoor random encounters).

- `maploot` 02 (`work/queue/maploot/02.opus.drlax-loot-in-dungeons.md`), approved by the owner, 2026-12-01, high
  priority: DRLAX guns, mod packs, powerups and the rest in dungeons at about 66%, leanings, shop rarity cuts. After
  `maploot` 01 merges (its report is the reference).

Merging: ask the owner before every merge (owner, 2026-11-28: "talk to me first before merging").

### Verified, waiting for the next merge

Batches 13-18 merged 2026-11-28 (see CHANGELOG.md; batch 18 landed as aed85493). New lanes start from
`integration`. Waiting:


### HUD follow-up and melee (approved by the owner, 2026-11-28)

- `hud` 02 (`work/queue/hud/02.opus.hud-hotkey-row.md`): mockup on `agent/hud-20261201-172057` (88e3ba0f), copy at
  `work/notes/20261201-hud-hotkeys-mockup.png`; waiting for the owner to approve it and choose placement. The committed
  PNGs are made from a game screenshot: drop them from the branch before merging.

### Skills (rules in `work/backlog/skills-in-doom.md`)

- Tutorial: when the Doomerfall tutorial is made (backlog, after the game is complete), it must explain buying skills
  with Skill XP.

### Movement and maps

- `badmesh` 01 (`work/queue/badmesh/01.opus.collision-blocks-half-a-room.md`), approved by the owner, 2026-11-28,
  medium priority: dungeon collision blocks half a room. DO NOT START until the owner's token limits reset.


### Bugs and small features

- `loopingaudio` 01 (`work/queue/loopingaudio/01.opus.sound-never-stops.md`), approved by the owner, 2026-11-28, medium
  priority: a sound effect loops forever. DO NOT START until the owner's token limits reset.


### Shops and encounters

- `shoplevels` 08 (`work/queue/shoplevels/08.opus.interior-quality-danger-and-armor-split.md`), approved by the
  owner, 2026-11-27: interiors take danger and loot from the building's quality (in and outside towns); leather and
  chain split Iron's slot, outside the stock limit. Stopped
  (blocked) on `agent/shoplevels-20261128-161359`; not continued under bug-fix-only mode.
- `outdoorguards` 01 (`work/queue/outdoorguards/01.opus.outdoor-guard-bots.md`): built, out of budget after 3 rounds,
  not verified, on `agent/outdoorguards-20261201-161357` (df5c4a89). Waiting for the owner: when a guard bot's stray
  shot kills a townsperson, is it (a) the player's crime, (b) impossible (guard bots cannot hurt townspeople, as in
  Daggerfall), or (c) a death with no crime? Then continue the lane.

### Held until a condition is met (may start without asking once it is)

- `townoverhangs` 01 (`work/queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md`): solid tops for town
  overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way.
- `daynight` first-town season (owner, 2026-11-26: when weekly and current usage are both at or below 10%): in a
  winter save the first town after launch loads in summer textures, because Doom builds it before Daggerfall sends the
  season. Options in `work/notes/20261126-145333.md`.
- `qabot` 02 (`work/queue/qabot/held/02.opus.god-mode-gun-tester.md`): god-mode gun tester. When usage is at or below
  10% (weekly and current), or at night while the owner sleeps and nothing else is queued. QA bot runs are long and
  run only overnight, 2AM to 7AM.
- `corpsekeep` 01: done, no code change: a DRLA paired run on `agent/corpsekeep-20261201-181407` (72cc9e23) shows corpses
  survive leaving, re-entry and save/load in Privateer's Hold (the location record fixed it).

### Downtime work (owner, 2026-11-26: "Lower priority, but do during downtime")

- `gunenchantments` 01 (`work/queue/gunenchantments/done/01.opus.gun-enchantments.md`): verified on
  `agent/gunenchantments-20261201-172523` (393a27c0); damage enchantments on guns use a pool, guns wear. Four owner
  questions (repairing enchanted guns, hiding enchantments with no gun effect, pool refills, enchantment damage and
  Skill XP). Waiting for a merge.
- `enchantedguns` 01 (`work/queue/enchantedguns/01.opus.enchanted-gun-names.md`), approved by the owner, 2026-11-27:
  enchanted guns recognisable by name (research first). After `gunenchantments` 01.
- `attributes` 09 (`work/queue/attributes/held/09.opus.int-per-gun-enchantments.md`), approved by the owner,
  2026-11-27, low priority: Intelligence and Personality scale gun enchantments, multiplied with each other. After
  `gunenchantments` 01, before `attributes` 07.

### Lowest priority (owner, 2026-11-27)

- `monsterdps` 01 (`work/queue/monsterdps/done/01.opus.monster-dps.md`): verified on `agent/monsterdps-20261201-175000`
  (eb031ac3), but it hard-codes 38 measured prices; with erratic strafing, plain projectiles and melee almost never hit,
  so hitscan and splash monsters doubled in price. Waiting for the owner: keep measured prices or blend them; give
  summoners and revivers corpses and allies in the test. Not for merge until answered. Its tool runs UZDoom without
  quiet_run.py; fix before reuse.
- `attributes` 05 (`work/queue/attributes/done/05.opus.speed-scales-climbing.md`): verified on
  `agent/attributes-20261201-180625` (0b7b4530); waiting for a merge.
- `attributes` 07 (`work/queue/attributes/held/07.sonnet.attribute-help-from-rules.md`), approved by the owner,
  2026-11-27, very low priority, only after every other attribute card is merged: correct the character sheet
  attribute help and add a check that catches drift.
- `damagestacking` 01 (`work/queue/damagestacking/01.opus.review-damage-stacking.md`), approved by the owner,
  2026-11-27, minimal priority (last in todo): review every damage bonus against "increased adds, more multiplies"
  and fix where appropriate.
