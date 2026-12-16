# 2026-12-14: Always keep the ability to load a Daggerfall save with no Doom save

**Verdict: Owner decided.**

The game can load a Daggerfall save that has no Doom save with it. This is protected: no change may break it. It is how saves stay compatible between
versions. When a Doom save, or the area it was made in, is no longer valid, the game detects that on loading, leaves the Doom save out, and loads the Daggerfall save alone.

Owner's words: "I think the solution would be 1. detect doom save or area invalidation on load 2. utilize ability to load a daggerfall save without a doom save as a
general compatibility measure between versions we should probably just load daggerfall but not doom saves since we have tried to keep support for this so far. Let's make a note if
one doesn't already exist in game designer that we protect the ability to read naked daggerfall saves for this purpose."

It was built in `work/queue/plainsaves/done/01.opus.load-plain-daggerfall-saves.md` (owner, 2026-11-23). See also `20261214-saves-after-updates-owner.md`.
