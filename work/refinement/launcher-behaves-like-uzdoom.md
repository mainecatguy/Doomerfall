# Proposal: the player launcher behaves like UZDoom

**Priority:** owner to set. **Model:** opus. Not approved. Proposal only: report back, change nothing.

Owner (2026-12-10): the launcher should generally behave as if it's UZDoom, so UZDoom's settings, sound, keybinds and
so on persist. The only exception: the player doesn't pick WADs or anything; they go straight into Doomerfall. That is
what the final launcher and bridge process should facilitate.

Look at how the player install launches today (`scripts/play/install.py`, the launcher, and the flags it passes to
UZDoom and Daggerfall Unity) and find everything that stops UZDoom behaving as it normally does for a player: forced
settings (for example `+vid_fullscreen 0`), test or dev flags in the player launch, a config or save location that
doesn't persist, and anything else.

Done when:
- A note in `work/notes/` lists each difference from plain UZDoom with its source line, and proposes for each one:
  drop it, keep it (and why Doomerfall needs it), or move it somewhere else. It also covers Daggerfall Unity's side
  where it affects the player (window, sound, its own settings).
- The note proposes the cards that would make the change, for the owner to approve.

Related: `work/queue/launcher/01.sonnet.fullscreen-as-uzdoom.md` is one of these differences; the proposal may fold it in.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
