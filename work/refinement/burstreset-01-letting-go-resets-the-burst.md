# Letting go of the trigger resets the Automatics burst bonus

Priority: unknown
Feature: Gun skill perks
Summary: the burst bonus resets the moment the player lets go of the trigger, and never while it is held.

Draft, not approved. Model: opus. Lane: `burstreset` 01.

**Runs after:** nothing.

At Automatics 25, the first 3 shots of a burst do 30% more damage. Today a new burst starts after 0.3 seconds without a shot, even if the
trigger is still held (`CountShot` in `DoomerfallAutomatics.zs`). So a slow enough gun gets the bonus on every shot of a held trigger.

Owner's words (2026-12-13): "CountShot in DoomerfallAutomatics.zs - yeah this was not the intended implementation. Letting go of the trigger
even for a moment should reset the bonus. Take a card, quote my exact words, we can fix this in a separate lane"

Done when:
- Letting go of the trigger, however briefly, gives the next 3 shots the bonus again.
- Holding the trigger gives the bonus only to the first 3 shots, however slowly the gun fires.
- The manual and the perk's text no longer mention 0.3 seconds.
