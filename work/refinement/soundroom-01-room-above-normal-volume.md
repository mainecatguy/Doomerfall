# Make room for sounds louder than normal

Priority: critical
Feature: Ammo and ammo tiers
Order: 5
Summary: the default master volume goes to 60% and every sound is turned down to match, so the game sounds the same but a sound can go up to 120%.

Draft, not approved. Model: opus. Lane: `soundroom` 01.

**Runs after:** nothing. `ammotypes` 05 (the sound of each ammo) runs after this.

The engine can't play a sound above 100% volume, and most sounds already play there. Turn everything down a little and the master volume up by the
same amount, so the game sounds as it does now but a chosen sound can go louder:

| | Today | After |
|---|---|---|
| Default master volume | 50% | 60% |
| A normal sound at full volume | 100% | 83.3% (100 / 120) |
| What the player hears from it | 50% | 50%, the same |
| The loudest a chosen sound can go | 100% of normal | 120% of normal |

- This covers everything the master volume controls: guns, monsters, music, menus and the rest.
- Give sounds a way to ask for up to 120% of normal. Past 120% they stop there, with no distortion.
- Nothing uses the extra room in this card. `ammotypes` 05 uses it for the loud ammos only.
- Never change a volume the player has set. Only the default changes. The volume sliders still go from 0 to 100%.

Owner's words (2026-12-13):

> Okay, let's do this:
> Master Volume now goes to 60% default.
> HOWEVER, we reduce all sound in the game from maximum accordingly, normally, so like 20%. So, our 60% master is 50% base master. So we have functionally given us the ability to go over 100% sound level to 120% for some sounds. Then we only do that for these very loud gun sounds. Let's take that as our first task, then we'll do the sound effects as I specified. Go ahead and draft that card and link me it and this second sound card.

> The one thing I don't want to happen is to find out we're overriding the user's sound settings or breaking something fundamental to make sounds louder than 100%.

Done when:
- With default settings, guns, monsters, music and menus are as loud as before. The notes give the measurements.
- A test sound asking for 120% plays 20% louder than normal without distorting, and one asking for 160% plays the same as 120%.
- A player's saved volume settings are the same before and after.
