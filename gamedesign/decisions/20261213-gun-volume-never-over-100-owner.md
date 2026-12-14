# 2026-12-13: Gun sounds never go over 100% volume

Asked about ammo sounds set above 100% volume, when the engine caps every sound at 100%. Owner:

> as for volume like yeah do it without truncating sound if sound would get truncated over the top of the range or something would get messed up I guess maybe just instead hit 100% it's not a huge deal if you can't go over 100% especially if that has undesirable side effects. The one thing I don't want to happen is to find out we're overriding the user's sound settings or breaking something fundamental to make sounds louder than 100%. So the rule on sounds over 100% is like doon't change the users volume don't fuck something up don't do anything crazy if it can't be done without actually fucking something up that being said I think many sounds ARE under 100% volume where we actually would make them louder without them breaking the sound effect max... so we only make things louder proportional to their current max... any sounds that are already topping out the loudest volume the SFX channel can play on DO NOT get any more loud anywhere... so we scale up sound linearly up to the natural max of their settings if we have such slack to do that for overmax sound but we DO NOT go over 100%. Additionally we might by default reduce all gun sounds by say 15% so we have room to move up. So if we don't already initially guns start at 85% or so.

Later the same day, told that 94 of the 97 shell and bullet guns already play at 100%:

> what are doom's defaults for sound volume settings. Whatever they are change our defaults so there's a correction for us starting at 85% while doing this. So we'll play gun sounds from 85% but also turn up the user's settings a little like 10% or something. Anyway, as for Black Powder, maybe 160% was too loud anyway, I'm good with 120%.

- Gun sounds start at about 85% so louder ammo has room.
- Louder ammo scales a sound up to 100% at most. A sound already at the top gets no louder.
- The default master volume goes up to make up for it: 50% to 60% (the exact number is the product owner's reading of "a little like 10%").
- A volume the player has set is never changed.
- Black Powder is 120%, not 160%.

Card: `work/refinement/ammotypes-05-sounds.md`.
