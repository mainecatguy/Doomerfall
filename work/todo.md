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

**BUG FIX ONLY until Wednesday 2026-12-02 (owner, 2026-11-28: "after these lanes complete we are going to bug fix only
mode. Only critical bug fixes until wednesday when our limits reset").** Start only critical bug cards. Lanes running
when this was said may finish; do not continue them if they stop short unless they are critical bug fixes. Everything
else waits.

### Top priority (owner, 2026-11-28)

- `winterground` 01 (`work/queue/winterground/01.opus.distant-ground-follows-season-and-climate.md`), approved by the
  owner, 2026-11-28, MAJOR bug: distant ground shows summer grass in winter. Takes the next free lane.
- `wrongdungeon` 01 (`work/queue/wrongdungeon/01.opus.doom-and-daggerfall-enter-same-dungeon.md`), approved by the
  owner, 2026-11-28, high priority bug: both games must enter the same dungeon.
- `interiorload` 01 (`work/queue/interiorload/01.opus.load-a-save-made-inside-a-building.md`), approved by the owner,
  2026-11-28, high priority bug: loading a save made inside a building must not freeze or stall quests.






Merging: ask the owner before every merge (owner, 2026-11-28: "talk to me first before merging").

### Verified, waiting for the next merge

Batches 13-18 merged 2026-11-28 (see CHANGELOG.md; batch 18 landed as aed85493). New lanes start from
`integration`. Waiting:

- `passiveguards` 02 (`agent/passiveguards-20261128-143559`): guards as in Daggerfall (includes the passiveguards 01
  work). Ran out of budget after the verifier's fixes; most scenarios rerun on the final build. Merge check: rerun
  door, steal and quest on the final exe.
- `drlafatigue` 01 (`agent/drlafatigue-20261128-151309`): DRLA punch and kick spend Daggerfall fatigue. Verified
  2026-11-28.
- `findnpccontrol` 01 (`agent/findnpccontrol-20261128-145721`): Find NPC as a rebindable control (default N).
  Verified 2026-11-28.
- `mapgen` 01 (`agent/mapgen-20261128-122232`): shared map generator proposal (report and research flags, default
  output byte-identical). Before merging, `git rm work/notes/20261128-113243.md` on the branch (it clashes with the
  loadprofile part-2 report). Its S-step cards need owner approval.

### HUD follow-up and melee (approved by the owner, 2026-11-28)

- `hud` 02 (`work/queue/hud/held/02.opus.hud-hotkey-row.md`), approved by the owner, 2026-11-28, lower priority, after
  `hud` 01: hotkey row. The owner approves its mockup before anything merges.

### Skills (rules in `work/backlog/skills-in-doom.md`)

- `perkpopups` 01 (`work/queue/perkpopups/01.opus.perk-popups-in-real-play.md`), approved by the owner, 2026-11-28,
  medium priority, ahead of other medium items: perk popups and fanfare in real play.
- `shotgunpush` 01 (`work/queue/shotgunpush/01.opus.shotgun-knockback-by-true-fire-rate.md`), approved by the owner,
  2026-11-27, answered 2026-11-28: knockback about 10/20 ft extra at Shotguns 75/100. Continue from its branch. Medium priority (owner, 2026-11-28),
  unless shotguns turn out broken.
- Tutorial: when the Doomerfall tutorial is made (backlog, after the game is complete), it must explain buying skills
  with Skill XP.

### Movement and maps


### Bugs and small features


### Shops and encounters

- `shoplevels` 08 (`work/queue/shoplevels/08.opus.interior-quality-danger-and-armor-split.md`), approved by the
  owner, 2026-11-27: interiors take danger and loot from the building's quality (in and outside towns); leather and
  chain split Iron's slot, outside the stock limit.
- `outdoorguards` 01 (`work/queue/outdoorguards/01.opus.outdoor-guard-bots.md`), approved by the owner, 2026-11-27:
  after passiveguards 02 merges: crimes outdoors (failed pickpocket, a shot watchman) bring guard bots Doom can see, as indoor guards do.
- `questfoes` 01 (`work/queue/questfoes/01.opus.quest-foe-packs.md`), approved by the owner, 2026-11-27: quest foes in
  town buildings and quest ambushes as mook packs.

### Held until a condition is met (may start without asking once it is)

- `townoverhangs` 01 (`work/queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md`): solid tops for town
  overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way.
- `daynight` first-town season (owner, 2026-11-26: when weekly and current usage are both at or below 10%): in a
  winter save the first town after launch loads in summer textures, because Doom builds it before Daggerfall sends the
  season. Options in `work/notes/20261126-145333.md`.
- `qabot` 02 (`work/queue/qabot/held/02.opus.god-mode-gun-tester.md`): god-mode gun tester. When usage is at or below
  10% (weekly and current), or at night while the owner sleeps and nothing else is queued. QA bot runs are long and
  run only overnight, 2AM to 7AM.
- `corpsekeep` (`work/queue/corpsekeep/held`): corpses vanish on leaving and re-entering Privateer's Hold. First check
  whether the location record rewrite fixed it.

### Downtime work (owner, 2026-11-26: "Lower priority, but do during downtime")

- `skillconverter` 01 (`work/queue/skillconverter/01.opus.convert-out-of-date-skills.md`), approved by the owner,
  2026-11-27, low priority: convert out-of-date character sheets on load so old saves never break.
- `gunenchantments` 01 (`work/queue/gunenchantments/01.opus.gun-enchantments.md`), approved by the owner, 2026-11-27,
  low priority: guns accept weapon enchantments; damage enchantments use a 90x pool (3x per hit). After `enchantgunskills` 01.
- `enchantedguns` 01 (`work/queue/enchantedguns/01.opus.enchanted-gun-names.md`), approved by the owner, 2026-11-27:
  enchanted guns recognisable by name (research first). After `gunenchantments` 01.
- `attributes` 09 (`work/queue/attributes/held/09.opus.int-per-gun-enchantments.md`), approved by the owner,
  2026-11-27, low priority: Intelligence and Personality scale gun enchantments, multiplied with each other. After
  `gunenchantments` 01, before `attributes` 07.

### Lowest priority (owner, 2026-11-27)

- `monsterdps` 01 (`work/queue/monsterdps/01.opus.monster-dps.md`), approved by the owner, very low priority
  (2026-11-27): measure monster DPS against an erratically strafing player and price them by the square-law rule.
- `attributes` 05 (`work/queue/attributes/held/05.opus.speed-scales-climbing.md`), approved by the owner, 2026-11-27,
  lowest priority: Speed scales climbing.
- `attributes` 07 (`work/queue/attributes/held/07.sonnet.attribute-help-from-rules.md`), approved by the owner,
  2026-11-27, very low priority, only after every other attribute card is merged: correct the character sheet
  attribute help and add a check that catches drift.
- `damagestacking` 01 (`work/queue/damagestacking/01.opus.review-damage-stacking.md`), approved by the owner,
  2026-11-27, minimal priority (last in todo): review every damage bonus against "increased adds, more multiplies"
  and fix where appropriate.
