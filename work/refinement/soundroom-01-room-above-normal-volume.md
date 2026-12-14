# Loud ammo plays louder than normal

Priority: critical
Feature: Ammo and ammo tiers
Order: 5
Summary: the default master volume goes to 60% and every sound is turned down to match, so the game sounds the same but the loud ammos can go up to 120%.

Draft, not approved. Model: opus. Lane: `soundroom` 01.

**Runs after:** `ammotypes` 05 (the sound of each ammo), merged.

**Waiting on:** the check for side effects (a Sonnet agent, 2026-12-13), then the owner deciding whether to do this at all.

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
- Give sounds a way to ask for up to 120% of full volume. Past that they stop there, with no distortion.
- Only the loud ammos use the extra room. The owner's numbers, against Regular at 100%:

  | Ammo | Volume | Plays at |
  |---|---|---|
  | Orichalcum | 120% | 120% |
  | Ebony Black Powder (bullets) | 120% | 120% |
  | Dwemer | 130% | 120% |
  | Ebony Sand (shells) | 130% | 120% |
  | Daedric | 140% | 120% |

- The Conqueror and Heavy Assault Shotguns play at 75% today and the Longhorn Revolver at 40% (F14), so those three have room for the full numbers.
- Never change a volume the player has set. Only the default changes. The volume sliders still go from 0 to 100%.

Owner's words (2026-12-13), in order. The 85% start for guns was replaced by the 80% for every sound:

> as for volume like yeah do it without truncating sound if sound would get truncated over the top of the range or something would get messed up I guess maybe just instead hit 100% it's not a huge deal if you can't go over 100% especially if that has undesirable side effects. The one thing I don't want to happen is to find out we're overriding the user's sound settings or breaking something fundamental to make sounds louder than 100%. So the rule on sounds over 100% is like doon't change the users volume don't fuck something up don't do anything crazy if it can't be done without actually fucking something up that being said I think many sounds ARE under 100% volume where we actually would make them louder without them breaking the sound effect max... so we only make things louder proportional to their current max... any sounds that are already topping out the loudest volume the SFX channel can play on DO NOT get any more loud anywhere... so we scale up sound linearly up to the natural max of their settings if we have such slack to do that for overmax sound but we DO NOT go over 100%. Additionally we might by default reduce all gun sounds by say 15% so we have room to move up. So if we don't already initially guns start at 85% or so.

> what are doom's defaults for sound volume settings. Whatever they are change our defaults so there's a correction for us starting at 85% while doing this. So we'll play gun sounds from 85% but also turn up the user's settings a little like 10% or something. Anyway, as for Black Powder, maybe 160% was too loud anyway, I'm good with 120%.

> Okay, let's do this:
> Master Volume now goes to 60% default.
> HOWEVER, we reduce all sound in the game from maximum accordingly, normally, so like 20%. So, our 60% master is 50% base master. So we have functionally given us the ability to go over 100% sound level to 120% for some sounds. Then we only do that for these very loud gun sounds. Let's take that as our first task, then we'll do the sound effects as I specified. Go ahead and draft that card and link me it and this second sound card.

> Well IF we do this we need to be careful that we DON'T touch every sound in the game lol. By default we should have the sound player play every sound at 80% volume unless otherwise specified. That would be the implementation.

> Take volume over 100% out of the card and put it in a card in refinement while we wait for the agent

Done when:
- With default settings, guns, monsters, music and menus are as loud as before, within 5%. The notes give the measurements.
- A test sound asking for 120% plays 20% louder than normal without distorting, and one asking for 160% plays the same as 120%.
- The loud ammos are louder than Regular on every gun, as in the table.
- No sound definition, gun or monster was changed.
- A player's saved volume settings are the same before and after.
