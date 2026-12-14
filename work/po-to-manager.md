# Product owner to manager

The product owner's outbox, and the orchestrator's inbox. The product owner adds one line per item. The orchestrator acts on each line,
then deletes it.

- 2026-12-13: `projectiletag` 01 is approved and ready, critical. Nothing it touches overlaps `gunflash` 01. Owner, on every card for the new
  ammo, flashes and tagging: "all cards related to this are critical priority (not in the sense that they're an emergency but this feature has my
  full attention and I do wish to playtest and finish it as the highest current priortiy)".
- 2026-12-13: running order for the ammo and tagging cards. Approved: `projectiletag` 01 and 02, `ammotypes` 01, 02, 03 and 08. The rest are drafts.
  Owner: "I don't want damage from the tag to be a blocker for this other stuff unless you think it's unavoidable. Let's try to parallelize this as
  much as we can without problems (but not more)".
  1. Now, side by side: `projectiletag` 01 and `ammotypes` 01.
  2. When `ammotypes` 01 is merged, side by side: `ammotypes` 02 and 03. They share a lane folder, so they need two lanes to run together.
  3. `ammotypes` 08 after 03, `ammotypes` 06 after 02, and `ammotypes` 04 after both 02 and 03.
  4. `ammotypes` 07 after 04.
  - `projectiletag` 02 runs once `projectiletag` 01 and `ammotypes` 01 are merged. Nothing waits for it.
  - `ammotypes` 05 is on hold: the owner is working out the sounds with F14. Not a lane task.
  - `burstreset` 01 is approved, very low priority (owner). It can run at any point and nothing waits for it.
- 2026-12-13: run `ammotypes` 08 on Opus at low effort. Owner: "approve bullets Black powder review let's go ahead and do it with Opus Low". The
  lane scripts don't seem to have a setting for effort.
