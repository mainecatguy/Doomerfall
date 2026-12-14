# Product owner to manager

The product owner's outbox, and the orchestrator's inbox. The product owner adds one line per item. The orchestrator acts on each line,
then deletes it.

- 2026-12-13: `projectiletag` 01 is approved and ready, critical. Nothing it touches overlaps `gunflash` 01. Owner, on every card for the new
  ammo, flashes and tagging: "all cards related to this are critical priority (not in the sense that they're an emergency but this feature has my
  full attention and I do wish to playtest and finish it as the highest current priortiy)".
- 2026-12-13: running order for the ammo and tagging cards. Each card also has a "Runs after" line. Only `projectiletag` 01 and `ammotypes` 02 (held) are approved so far;
  the rest are drafts. A lane runs its cards by number without checking the other lane, so keep a card held until what it runs after is merged.
  1. `projectiletag` 01 and `ammotypes` 01, at the same time
  2. `projectiletag` 02, after both
  3. `ammotypes` 02, then 03
  4. `ammotypes` 04 and 06, after 03
  5. `ammotypes` 07, after 04
  - `ammotypes` 05 can run at any point.
