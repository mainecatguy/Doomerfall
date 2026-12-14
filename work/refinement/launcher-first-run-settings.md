# Doomerfall's starting settings apply once, then the player's own choice persists

Priority: medium
Feature: Play installer and launcher

Draft, not approved. Model: opus. Lane: `launcher` 03. Depends on nothing.

The player launcher sets UZDoom settings on every start, so a player who changes them in Doom's Options gets them reset at the
next start (tested in `work/notes/20261214-114641.md`): `gl_bloom 1`, `gl_light_shadowmap 1`, `gl_ssao 2`, `gl_lens 1` from
`launcher/main.cpp`, and `wipetype 0`, `i_soundinbackground 1` from `scripts/play/install.py`'s `play.bat`. In the player
install these become starting values: set when the player's Doomerfall config does not exist yet, and never again. Launches
that do not go through the player install (tests, demos) keep today's behaviour. architecture.md, Graphics, says which applies
where.

Owner's words: (2026-12-10, recorded as a summary, not a quote) the launcher should generally behave as if it's UZDoom, so
UZDoom's settings, sound, keybinds and so on persist; the only exception is that the player doesn't pick WADs and goes straight
into Doomerfall. (2026-12-14) "Approve but be careful don't do spaghetti code if theres not an obviously clean correct way to do
this send it back do not hesitate to do so if there are problems."

Done when:
- In the player install, with a new `run\uzdoom.ini`, the first start has those six values; after changing each in Options and
  restarting, the player's values are still set.
- A test or demo launch without the player install still gets the graphics settings on every start.
- Stock `DOOM.WAD` E1M1, plain and with the DRLA set, is unchanged.
