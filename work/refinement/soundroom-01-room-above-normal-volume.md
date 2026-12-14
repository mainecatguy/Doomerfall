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
| A normal sound at full volume | 100% | 80% |
| What the player hears from it | 50% | 48%, too close to tell apart |
| The loudest a chosen sound can go | 100% of normal | 120% of normal |

- Do it in one place: the sound player plays every sound at 80% of its own volume unless told otherwise. Never edit sounds, guns or monsters one by
  one. A sound that already has its own lower volume keeps it, and the 80% applies on top.
- Music has its own volume code but uses the same master volume, so it gets the same 80% there.
- Give sounds a way to ask for up to 120% of normal. Past 120% they stop there, with no distortion.
- Nothing uses the extra room in this card. `ammotypes` 05 uses it for the loud ammos only.
- Never change a volume the player has set. Only the default changes. The volume sliders still go from 0 to 100%.

Owner's words (2026-12-13):

> Okay, let's do this:
> Master Volume now goes to 60% default.
> HOWEVER, we reduce all sound in the game from maximum accordingly, normally, so like 20%. So, our 60% master is 50% base master. So we have functionally given us the ability to go over 100% sound level to 120% for some sounds. Then we only do that for these very loud gun sounds. Let's take that as our first task, then we'll do the sound effects as I specified. Go ahead and draft that card and link me it and this second sound card.

> The one thing I don't want to happen is to find out we're overriding the user's sound settings or breaking something fundamental to make sounds louder than 100%.

> Well IF we do this we need to be careful that we DON'T touch every sound in the game lol. By default we should have the sound player play every sound at 80% volume unless otherwise specified. That would be the implementation.

Done when:
- With default settings, guns, monsters, music and menus are as loud as before, within 5%. The notes give the measurements.
- A test sound asking for 120% plays 20% louder than normal without distorting, and one asking for 160% plays the same as 120%.
- No sound definition, gun or monster was changed.
- A player's saved volume settings are the same before and after.
