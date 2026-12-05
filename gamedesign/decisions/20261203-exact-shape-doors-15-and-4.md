## 2026-12-03: Exact-shape doors 15 and 4 in Privateer's Hold [maps][collision]

Question (`work/questions/20261203-exact-shape-doors.md`): door 15 (45-degree diagonal doorway) cannot be walked
through when open on exact-shape maps; door 4's open leaf stops an imp (needs 13.125, widest gap 13). Options for door
15: (a) widen diagonal doorways past the model, (b) thin or move the open leaf's collision, (c) accept, (d) defer to
round player collision. Options for door 4: backlog it, or accept.

- **Verdict:** Follows clearly (door 15: already decided by the owner and built; door 4: not an owner question, where it
  is filed decided as minor).
- **Answer:**
  - Door 15: option (b), which is done. The owner gave the direction for run 20261203-183658: "make the open leaf's
    collision follow the real thin leaf on diagonal doors, so the 10.5 player fits; do not widen walls"
    (`work/notes/20261203-183658.md`, line 3). That run made the leaf's links follow its real thickness at any angle
    (`DFDoor.thinLinks`, `LinkSize(angle)`). Door 15 now passes the walk test (privateers_doors 58 doors, 0 failed rows).
    It was verified and merged as batch 26 (c3a62dd6, 67e56194). The question file is out of date: `dungeonshape` 03 is
    no longer blocked. All that is left is the owner's play-test of door 15 in `review\exact-shape-paired-20261203-3`.
  - Door 4: accept it for now and do not raise it. Record the 0.125-unit imp shortfall with the monster squeeze notes.
    Filing it in backlog `exact-collision-gameplay-effects` or beside the "Demons through open doorways" future idea is
    decided as minor, since both build nothing now.
- **Rests on:**
  - The owner's door 15 instruction above. "Do not widen walls" strikes (a). The instruction itself picks (b) over (c)
    and (d).
  - Batch 6 (`decisions/20261127-qa-batch6-owner.md`): "only raise collision trade-offs that trap the player or make the
    game unplayable". At door 4 the player walks through, and only an imp is held at one open leaf.
  - `work/future-ideas.md`, owner 2026-12-02: monsters held by open leaves ("Demons through open doorways") were "moved
    out, too small for this stage". Door 4 is the same kind of case.
  - Inference: door 4 is the monster squeeze problem that run 183658 already pointed to `exact-collision-gameplay-effects`.
- **Challenge:**
  - Could door 4 trap the player in some way, for example if a quest foe must reach the player through it? No. The
    player passes, and monsters wait or go another way, as at the 45 of 46 grid doorways that fail for Demons.
  - Could (d), round player collision, still be needed later? Possibly. It is a separate engine and architecture change
    that would be Deferred, and nothing here needs it now.
  - Flag: the owner's door 15 instruction is recorded only in a run note, not in a decision or topic file. Whoever
    records owner answers should log it. Kept as Follows clearly.
