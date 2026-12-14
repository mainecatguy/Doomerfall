# Loud ammo plays louder than normal

Priority: unknown
Feature: Ammo and ammo tiers
Summary: some ammos play louder than a gun's normal volume. Holds the owner's numbers.

Not planned for now (owner, 2026-12-13). `ammotypes` 05 plays these ammos at 100%.

| Ammo | The owner's number |
|---|---|
| Orichalcum | 120% |
| Dwemer | 130% |
| Ebony Sand (shells) | 130% |
| Daedric | 140% |
| Ebony Black Powder (bullets) | 160% at first, then 120% |

**The limit that can't be broken:** no sound ever plays louder than the player's master volume allows.

94 of the 97 shell and bullet guns already play at 100% (F14), so there is no room without one of these:
- **Lifting the limit on just the loud shots.** The owner ruled this out, because it goes over the master volume.
- **Every sound at 80% and the default master volume at 60%.** The owner's plan. A check of the code (2026-12-13, not tested in game) found that players
  with saved settings would get a game about 20% quieter, that someone at 100% master volume couldn't turn it back up, and that music is set in more than one place.

Owner's words (2026-12-13), in order:

> as for volume like yeah do it without truncating sound if sound would get truncated over the top of the range or something would get messed up I guess maybe just instead hit 100% it's not a huge deal if you can't go over 100% especially if that has undesirable side effects. The one thing I don't want to happen is to find out we're overriding the user's sound settings or breaking something fundamental to make sounds louder than 100%. So the rule on sounds over 100% is like doon't change the users volume don't fuck something up don't do anything crazy if it can't be done without actually fucking something up that being said I think many sounds ARE under 100% volume where we actually would make them louder without them breaking the sound effect max... so we only make things louder proportional to their current max... any sounds that are already topping out the loudest volume the SFX channel can play on DO NOT get any more loud anywhere... so we scale up sound linearly up to the natural max of their settings if we have such slack to do that for overmax sound but we DO NOT go over 100%. Additionally we might by default reduce all gun sounds by say 15% so we have room to move up. So if we don't already initially guns start at 85% or so.

> what are doom's defaults for sound volume settings. Whatever they are change our defaults so there's a correction for us starting at 85% while doing this. So we'll play gun sounds from 85% but also turn up the user's settings a little like 10% or something. Anyway, as for Black Powder, maybe 160% was too loud anyway, I'm good with 120%.

> Okay, let's do this:
> Master Volume now goes to 60% default.
> HOWEVER, we reduce all sound in the game from maximum accordingly, normally, so like 20%. So, our 60% master is 50% base master. So we have functionally given us the ability to go over 100% sound level to 120% for some sounds. Then we only do that for these very loud gun sounds. Let's take that as our first task, then we'll do the sound effects as I specified. Go ahead and draft that card and link me it and this second sound card.

> Well IF we do this we need to be careful that we DON'T touch every sound in the game lol. By default we should have the sound player play every sound at 80% volume unless otherwise specified. That would be the implementation.

> Take volume over 100% out of the card and put it in a card in refinement while we wait for the agent

> no we definitely must not EVER violate the contract that volume doesn't exceed master volume. that's an inviolable limit. Anyway... for now... put loudness going over 100% in the backlog just hold on to my original numbers as for the actual sound card. Anyway. I'm good with all this. One thing we need to be careful to do is not load different sounds when they change ammo, tehse should just be distortion effects, we don't duplicate sounds or something right we just want to have modifiers to sound effects in the engine playback unless that's problematic to add
