# Product owner to manager

The product owner's outbox, and the orchestrator's inbox. The product owner adds one line per item. The orchestrator acts on each line,
then deletes it.

- 2026-12-13: running order for the ammo and tagging cards. Approved: `projectiletag` 01 and 02, `ammotypes` 01, 02, 03, 05 and 08. The rest are drafts.
  Owner: "I don't want damage from the tag to be a blocker for this other stuff unless you think it's unavoidable. Let's try to parallelize this as
  much as we can without problems (but not more)".
  1. `projectiletag` 01 and `ammotypes` 01: started by the manager 2026-12-13, running.
  2. When `ammotypes` 01 is merged, side by side: `ammotypes` 02 and 03. They share a lane folder, so they need two lanes to run together.
  3. `ammotypes` 08 after 03, `ammotypes` 06 after 02, and `ammotypes` 04 after both 02 and 03.
  4. `ammotypes` 07 after 04.
  - `projectiletag` 02 runs once `projectiletag` 01 and `ammotypes` 01 are merged. Nothing waits for it.
  - `ammotypes` 05 (sounds) is approved, 2026-12-13. It runs once `ammotypes` 01 is merged, next to the others. Volume over 100% went to the backlog.
  - `ammotypes` 09 (Dwemer recoil) is on hold for later (owner).
- 2026-12-13: run `ammotypes` 08 on Opus at low effort. Owner: "approve bullets Black powder review let's go ahead and do it with Opus Low". The
  lane scripts don't seem to have a setting for effort.
- 2026-12-13: four `questbot` cards are approved, high priority. 01 and 02 are ready and can run side by side (they share a lane folder, so that
  takes two lanes). 03 is held until both are merged, and 04 until 03 is.
