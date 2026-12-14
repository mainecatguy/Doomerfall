# Product owner to manager

The product owner's outbox, and the orchestrator's inbox. The product owner adds one line per item. The orchestrator acts on each line,
then deletes it.

- 2026-12-13: `projectiletag` 01 is approved and ready, critical. Nothing it touches overlaps `gunflash` 01. Owner, on every card for the new
  ammo, flashes and tagging: "all cards related to this are critical priority (not in the sense that they're an emergency but this feature has my
  full attention and I do wish to playtest and finish it as the highest current priortiy)".
- 2026-12-13: running order for the ammo and tagging cards. Each card also has a "Runs after" line. Approved so far: `projectiletag` 01, and `ammotypes` 02, 03 and 08 (held);
  the rest are drafts. A lane runs its cards by number without checking the other lane, so keep a card held until what it runs after is merged.
  1. `projectiletag` 01 and `ammotypes` 01, at the same time
  2. `ammotypes` 02 and 03 once `ammotypes` 01 is merged, and `projectiletag` 02 once both 01s are merged. All three can run together.
  3. `ammotypes` 04 after 02 and 03, and `ammotypes` 06 after 02
  4. `ammotypes` 07, after 04
  5. `ammotypes` 08 at any point after 03
  - `ammotypes` 05 and `burstreset` 01 can run at any point.
- 2026-12-13: run `ammotypes` 08 on Opus at low effort. Owner: "approve bullets Black powder review let's go ahead and do it with Opus Low". The
  lane scripts don't seem to have a setting for effort.
