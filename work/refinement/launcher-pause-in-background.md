# Doom pauses when the player alt-tabs, as UZDoom does

Priority: medium
Feature: Play installer and launcher

Draft, not approved. Model: opus. Lane: `launcher` 04. Depends on nothing; can run after or beside `launcher` 03.

`play.bat` passes `+i_pauseinbackground 0` (added 2026-11-23, when Daggerfall's window still appeared on the player's desktop
and took focus at start). So Doom keeps running while the player is alt-tabbed away, and it overwrites the player's own
"pause in background" choice every start. Daggerfall now runs on a hidden desktop, and pause sync makes Daggerfall pause with
Doom's background pause (`work/notes/20261213-162759-pausesync.md`). Stop forcing it, so UZDoom's setting applies (on by
default).

Owner's words: (2026-12-10, recorded as a summary, not a quote) the launcher should generally behave as if it's UZDoom, so
UZDoom's settings, sound, keybinds and so on persist; the only exception is that the player doesn't pick WADs and goes straight
into Doomerfall. (2026-12-14) "Approve but be careful don't do spaghetti code if theres not an obviously clean correct way to do
this send it back do not hesitate to do so if there are problems."

Done when:
- In the player install, alt-tabbing away pauses Doom and Daggerfall's clock, and turning "pause in background" off in Options
  persists across restarts.
- New Game, Load Game and fast travel to an unconverted town still finish in a paired run with default settings.
