# Daggerfall Unity IMGUI path stalls when the window gets few GUI events

Priority: unknown
Feature: unknown

**What is wrong:** the whole IMGUI path in Daggerfall Unity depends on the window getting GUI events. In a paired game Daggerfall ran at about 4 fps with almost no GUI calls for 30+ s. The fix on card 13.opus.load-in-building-quest-stall.md covers only the HUD fade. Cause unknown; the agent suggests VSync presents on the private desktop or a sleeping display.

**Evidence:** `review/quest-foes/run/t5-df.log` (quest-foes t5, 11-28); `work/notes/20261203-193341.md` (12-03 batch25 runs show the same ~250 ms frames). Related: `20261203-slow-frames-after-load-vsync.md` and `20261204-paired-tests-vsync-display-off.md` cover the slow frames, not the OnGUI dependency.

**What it could break:** Daggerfall menus rendered for Doom, NPC dialogs and anything else drawn in OnGUI would stall or lag.

**Confidence:** medium that it can recur on real machines.

Source: 20261204-232332 round 2.
