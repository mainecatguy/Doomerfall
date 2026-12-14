# Review Black Powder on every bullet gun

Priority: critical
Feature: Ammo and ammo tiers
Order: 8
Summary: try every bullet gun in DRLA and base Doom with Black Powder and report which ones behave oddly.

Draft, not approved. Model: opus. Lane: `ammotypes` 08.

**Runs after:** `ammotypes` 03, merged.

Black Powder makes a gun fire one shot, hold its idle frame for at least as long as the shot's animation took, then fire again. That may look
or work wrong on some guns, most likely those that wind up before firing or wind down after. Check every bullet gun and report. Don't fix
anything in this card.

Owner's words (2026-12-13):

> Go ahead and tell it I'm gonna take a secondary task to review every single bullet weapon in DRLA and base doom and check for weird behavior. It shouldn't do that check, we will do it later. Also take that as a task. The main offenders or problems are guns that have windup or cooldown animations. The minigun is the main offender I can think of but there are probably a few others.

> I think what we need to do is instead of halving the animation insert idle frames equal to the length of the animation as a minimum between shots. So, for example, if you're using the ChainGun it goes whirr, shoots one shot, stops for a moment, then goes whirr again. This may be broken on some guns (especially Minigun). If it is press forward with it anyway although it should not CTD even f it looks stupid.

Done when:
- The notes list every bullet gun in DRLA and base Doom, each fired with Black Powder by single shots and with the trigger held, in every firing
  mode it has.
- Each gun is marked fine or odd. For an odd one, the notes say what happens, why, and whether it winds up or down.
- Any crash is reported first, with the steps that cause it.
