# Character creation's sound follows Doom's volume settings

Priority: medium-low
Feature: Play installer and launcher

Draft, not approved. Model: opus. Lane: `launcher` 05. Depends on nothing.

During character creation, Daggerfall plays its own music and cinematics (`DoomerfallNewGame.BeginCreation` turns its sound
on). They play at Daggerfall's own volume settings, which the player cannot reach in Doomerfall, and Doom's volume sliders do not
change them. Make them follow Doom's master, music and sound effects volume, as every other sound in the game does.

Owner's words: (2026-12-10, recorded as a summary, not a quote) the launcher should generally behave as if it's UZDoom, so
UZDoom's settings, sound, keybinds and so on persist; the only exception is that the player doesn't pick WADs and goes straight
into Doomerfall. (2026-12-14) "Approve but be careful don't do spaghetti code if theres not an obviously clean correct way to do
this send it back do not hesitate to do so if there are problems."

Done when:
- With Doom's master volume at 0, character creation is silent; at a middle setting it is quieter than at full; music and sound
  effects sliders each change their part.
- Without Daggerfall, Doom's sound is unchanged.

Links: `work/notes/20261214-114641.md` (D5).
