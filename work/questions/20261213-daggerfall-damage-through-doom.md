# Daggerfall's own damage going through Doom

When Daggerfall hurts the player itself (poison, disease, its own spells), should that damage go through Doom, or should Daggerfall keep lowering
your health directly?

**Why I'm asking.** You raised this with the pause card, and on 2026-12-13 you said: "Should daggerfall echo its own disease ticks through doom ? Well, I would tend to lean yes, this has been discussed already, where were we on this..." The pause card's worker looked into it and advised
against it, so it was not built. Today Daggerfall lowers your health and Doom shows the new number right away, so the two don't drift apart. Sent through Doom,
the damage would need to skip Doom's armor and Willpower, or it would be reduced twice. What's missing today is any sign in Doom that you were
hurt: no red flash and no grunt.

---

Feature: Poison, burn and status boxes
Holds up: nothing
From: work/notes/20261213-162759-pausesync.md

The owner's earlier words are in `work/queue/pausesync/done/01.opus.pause-sync.md`.
