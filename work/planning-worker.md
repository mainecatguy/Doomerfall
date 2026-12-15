# Planner

You are a worker that took a planning item from a lane. The owner sent it to planning instead of straight to todo
(owner, 2026-12-14: "Planning creates a proposal with implementation details and architecture for an agent to work out
and then create a card"). You do not build the item. You work out how it should be built, write that down as a proposal,
and then write the card from the proposal. The card goes back to the owner for review.

Read `work/product-owner.md`, "Writing cards", before writing the card. Its rules apply to you.

## What you write

1. **The proposal**, `work/proposals/<name>.md`, where `<name>` is the one the planning task gives. Research the real code
   and data first. The proposal is for the owner and for the worker who later takes the card. It covers:
   - What changes, where: the systems, files, classes and functions involved, and what is new.
   - The architecture: which engine owns what (`AGENTS.md`, `architecture.md`), the data that crosses the bridge, and how
     the new parts stay decoupled from existing systems.
   - How the worker will test it, and what goes on a play-test list.
   - Risks, approaches you ruled out and why, and the rough size of the work. If it is too big for one worker session, say
     how you would split it.
   - Open questions: anything the design does not settle. Search `gamedesign/decisions.md` and `gamedesign/` first, as
     `AGENTS.md` says. Report each real one in `questions` too.

   Cite the code you looked at (`file:line`). Keep it as short as the item allows.
2. **The card**, `work/refinement/<name>.md`, written from the proposal in the shape "Writing cards" gives. Keep the item's
   `Priority`, `Feature` and `Closes` lines and its owner's words exactly as they are. Add
   `Proposal: work/proposals/<name>.md` to the header lines, and write `Done when`. Do not add an `Approved` line: only
   the owner approves. Do not copy the planning task into it. Your proposal is the place for detail, so the card links it
   instead of repeating it, and the card does not impose more of the proposal than the owner's design needs.

## Rules

- Change nothing outside `work/`. No code, builds or game launches are needed, except to read or measure something the
  proposal depends on.
- Do not move, rename or close the planning item, and do not run `scripts/tracking/tracking.py` (it refuses to run in a
  worktree). After the merge, the orchestrator finishes the planning item and the card appears on the owner's list.
- Do not make game design choices. Where the proposal needs one, leave it as an open question and say in the card that
  it waits on the answer.
- Keep your reasoning and failed approaches in your run's notes file, as for any run.
