# A quest target loses its protection from other monsters when the player comes back

Priority: medium
Feature: Two games, one world
Closed: 2026-12-14, by 01.opus.protection-after-returning.md in lane questshield
Summary: approved to fix, `questshield` 01. The reported loss of quest foes and townspeople was wrong, but this is real. Rewritten 2026-12-14.

**The first report was wrong:** quest foes and townspeople aren't being wiped out this way.

**What a player would see:** hurt or move a quest target, leave, and come back. Other monsters can now attack and kill it, which breaks the owner's 2026-12-10 rule. A
target met for the first time is fine. High confidence from the code; not seen in a run.

**Also likely, with no harm found:** while a new game's starting place loads, the player is meant to be frozen and unhurtable, and probably isn't.

**Why it happens:** Doom's world moves in steps, 35 a second. Daggerfall's messages are handled between steps. Doom throws away anything created, and any change to the
player, between steps. So our code must only change the world inside a step. Most of it does, by habit, but nothing checks it. Saving and loading can't, and have
their own protection.

**Ways to protect it** (they can be combined):

| Way | What it gives | Cost |
|---|---|---|
| 1. Fix only the known spots | Fixes what's above | Small. A new feature could make the same mistake. |
| 2. Write the rule down, and make the city guards follow it too | One rule for everything but saving and loading | Small to medium. Guards need testing again. |
| 3. Stop Doom throwing the changes away, each time Daggerfall's messages are handled | Covers all this code, including new features | About one line. Speed cost not measured. Hides mistakes. |
| 4. Turn off the part of Doom that does this in single player (it's for online play) | Removes the whole problem | Small engine change. Needs checks in plain Doom and with DRLA. |
| 5. An alarm in test runs | Finds new mistakes early | Small. Protects nothing by itself. |

**Owner (2026-12-14):** approved ways 1 and 5, `questshield` 01.

**Not checked:** nothing was run, so the lost protection and ways 3 and 4 are untested.

**Evidence** (under `UZDoom/src/`): `d_main.cpp` about 1605 (messages handled between steps); `d_net.cpp` 2329 and 2352; `common/objects/dobject.cpp` 819 (throws away new things);
`playsim/p_user.cpp` 1787 and about 1975 (no single player exception; the player is restored); `dd_monsters.cpp` 584 and about 888 (the protection given at the wrong time);
`playsim/dd_treadmill.cpp` about 1008 (`Restore` doesn't give it); `dd_bridge.cpp` 2477 (the new game freeze). The test in `work/notes/20261212-101516.md` covered only a new target.
