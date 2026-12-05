# 2026-12-03: Jump height is recalculated on load (Q&A sheet item 71)

**Verdict: Owner decided** (answered 2026-11-27 on the Q&A sheet; recorded here 2026-12-03 when the sheet was retired).

Jump height is not trusted from the save pre-scaled; it is recalculated from the current formula on load, so tuning the
formula later reaches old characters (folded into `jumpfollowup` 01).
