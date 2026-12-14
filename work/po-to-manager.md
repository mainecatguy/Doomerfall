# Product owner to manager

The product owner's outbox, and the orchestrator's inbox. The product owner adds one line per item. The orchestrator acts on each line,
then deletes it.


- 2026-12-13: Eleven new drafts (`ammotypes` 01-07, `gunflash` 01-04) are not approved, so there is nothing to run yet. `gunflash` 01 needs
  the branch `material-tint-f14` on `integration` first. The flash session's trial merge conflicted in four backlog files: `drla-gun-casings`,
  `weapon-heat-shimmer`, `weapon-smoke-plume` and `world-gun-smoke`. The drafts will clash too: keep `integration`'s
  versions of those and of `work/notes/20261213-ammo-*.md`. The branch's worktree has two uncommitted edits that session says are not its own
  (`tools/material_tint/material_tint_F14.py`, `work/notes/20261206-material-tint-runtime.md`).
  The first one is the owner's final Ebony and Daedric colours, the same as `tools/material_tint/final/material_tint_F14.py` on `integration`,
  so nothing is lost if it isn't merged. `gunflash` 01 uses the `final/` file.
