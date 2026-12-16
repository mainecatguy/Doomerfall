# A script function stops working if it has `if (false) { break; }` in it

Priority: low
Feature: Two games, one world
Summary: for the owner to read: a real UZDoom bug, but no script we checked has it. Tested 2026-12-14.

**Answer:** the owner was close. It's a real bug, but it breaks the one script function that contains it, not the whole engine.

**What happens:** when an `if` can never be true and has a `break` or `continue` inside, UZDoom damages the start of that function. It then skips most of what it should do,
with no error. It can happen in any loop as well as a `switch`. In the worst case, the game crashes while loading or freezes.

**Is it hurting players today?** There's no sign of it. All 128,738 script functions in UZDoom, Doomerfall and DRLA were checked, and none has the damage. Colorful Hell and
Schism were only checked by searching their text; Walpurgis wasn't checked.

**Whose bug:** UZDoom's own. We've never changed that part of it.

**Suggestion:** fix it without hurry. It looks like about five lines in the engine, low risk, not built or tested. The danger is future scripts and other people's mods, where
it would be very hard to spot. Until then, our scripts shouldn't put `break` or `continue` under an `if` with a fixed value.

**A second, related bug:** in a `switch` on a fixed value, a `break` inside an `if` is ignored. UZDoom does warn about that one. Our scripts weren't searched for it.

**Evidence** (`UZDoom/src/common/scripting/backend/`): `codegen.cpp` 11384-11394 drops the dead `if` but keeps its `break` in the list of jumps to fill in (12136); 11248 and 11468 then
write that jump over the function's first instruction (`vmbuilder.cpp` 752). Tests, results and the tool that finds damaged functions: `D:/dev/DoomDaggerfall-build/zscript-break/`.
