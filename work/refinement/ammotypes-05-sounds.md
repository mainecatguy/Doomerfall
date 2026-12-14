# Each ammo sounds different

Priority: critical
Feature: Ammo and ammo tiers
Order: 5
Summary: each ammo changes the gun's own shot: volume, pitch, bass and treble.

Draft, not approved. Model: opus. Lane: `ammotypes` 05.

**Runs after:** `soundroom` 01, merged. It makes the room for sounds louder than normal.

Change the gun's own firing sound with the loaded ammo. The numbers are the same for shells and bullets and for every gun:

| Ammo | Volume | Pitch | Bass | Treble |
|---|---|---|---|---|
| Regular | 100% | 1.00 | 0 | 0 |
| Steel | 100% | 0.97 | 0 | 0 |
| Silver | 100% | 1.04 | 0 | 0 |
| Moonstone | 60% | 1.15 | -6 dB | 0 |
| Dwemer | 130% | 0.87 | +3 dB | 0 |
| Adamantium | 100% | 1.05 | 0 | +3 dB |
| Orichalcum | 120% | 0.76 | 0 | 0 |
| Mithril | 50% | 1.05 | -6 dB | 0 |
| Ebony Sand (shells) | 130% | 0.88 | +6 dB | 0 |
| Ebony Black Powder (bullets) | 120% | 0.69 | +9 dB | 0 |
| Daedric | 140% | 0.81 | +6 dB | 0 |

The owner set these by ear in F14's sound tool, and later lowered Black Powder from 160%. Bass and treble are F14's starting numbers, which the owner heard and left alone. Bass is
everything below 200 Hz, treble everything above 3000 Hz, and lower pitch also plays slower.

**Volume rules:**
- 100% in the table is the gun's normal volume, as loud as today.
- `soundroom` 01 lets a sound go up to 120% of normal. An ammo above that stops at 120%, so on most guns Dwemer, Orichalcum, Ebony Sand, Black
  Powder and Daedric are equally loud, and pitch and bass tell them apart.
- A gun that plays below full volume has more room: the Conqueror and Heavy Assault Shotguns play at 75%, and the Longhorn Revolver at 40% (F14).
- Never change a volume the player has set, and never cut off or distort a sound to make it louder.

**Bass and treble:** the engine has no control for these on a single sound. F14's untried idea is to make changed copies of the sounds when the
game loads. Nearly all the firing sounds are recorded close to maximum, so a copy with more bass needs to be made quieter to fit, or it
distorts. If this can't be done cleanly, use volume and pitch only and say so in the notes.

Dwemer's recoil is its own card, `ammotypes` 09.

Owner's words (2026-12-13):
- "Additionally these should alter the sound effect. For example, black powder should sound a bit deeper, with the base amplified,
  and/or slower. Most should be smaller alterations with raises or lowering the pitch."

Further clarification (2026-12-13): "Sounds you don't necessarily have the ability to do much more than maybe a few knobs - volume and
pitch and maybe a little else. so don't prescribe anything you can't do also silver wouldn't sound "clean" Daedric would be loud and
not a "rush of fire" sound. In general they all need to be gunshot sounds.You absolutely cannot play the sound every few shots."

On hold (owner, 2026-12-13): "Sound actually needs to be sounds I can listen to and preview, not gameplay changes. Those aren't ready. I need to check how this is. We need to basically create an editor and then I can play the sound of all weapons + material combinations. Maybe we could have the tool play the transformed, extracted wave file. But for now this needs to be a tool level implementation. Go ahead and actually send this off to F14 to work on, a prototype for testing the sounds, rather than taking a laned task for orchestrator. Sounds meanwhile will be placed on hold until I'm done working with F14."

The sounds, as F14 passed it on (owner, 2026-12-13): "Here are numbers I was satisfied with. That being said this was great. Go ahead and write these numbers up for sounds and send them back to PO"

On volume (owner, 2026-12-13):

> as for volume like yeah do it without truncating sound if sound would get truncated over the top of the range or something would get messed up I guess maybe just instead hit 100% it's not a huge deal if you can't go over 100% especially if that has undesirable side effects. The one thing I don't want to happen is to find out we're overriding the user's sound settings or breaking something fundamental to make sounds louder than 100%. So the rule on sounds over 100% is like doon't change the users volume don't fuck something up don't do anything crazy if it can't be done without actually fucking something up that being said I think many sounds ARE under 100% volume where we actually would make them louder without them breaking the sound effect max... so we only make things louder proportional to their current max... any sounds that are already topping out the loudest volume the SFX channel can play on DO NOT get any more loud anywhere... so we scale up sound linearly up to the natural max of their settings if we have such slack to do that for overmax sound but we DO NOT go over 100%. Additionally we might by default reduce all gun sounds by say 15% so we have room to move up. So if we don't already initially guns start at 85% or so.

> what are doom's defaults for sound volume settings. Whatever they are change our defaults so there's a correction for us starting at 85% while doing this. So we'll play gun sounds from 85% but also turn up the user's settings a little like 10% or something. Anyway, as for Black Powder, maybe 160% was too loud anyway, I'm good with 120%.

This replaces starting guns at 85% (owner, 2026-12-13):

> Okay, let's do this:
> Master Volume now goes to 60% default.
> HOWEVER, we reduce all sound in the game from maximum accordingly, normally, so like 20%. So, our 60% master is 50% base master. So we have functionally given us the ability to go over 100% sound level to 120% for some sounds. Then we only do that for these very loud gun sounds. Let's take that as our first task, then we'll do the sound effects as I specified. Go ahead and draft that card and link me it and this second sound card.

Done when:
- Every shell and bullet gun's shot changes with the loaded ammo, on every shot, and follows the table and the volume rules. Regular ammo, reloads and other gun sounds
  are unchanged.
- Every louder ammo is louder than Regular on every gun, and nothing distorts.
- The notes give the owner a short list of guns and ammos to listen to.

Links: `work/notes/20261213-ammo-sounds-owner-numbers.md` (F14's write-up) and the sound tool in `tools/ammo_sounds`, both on branch `material-tint-f14` at
commit ba392103, not merged yet; `work/notes/20261213-ammo-types-proposal.md` (its "Sound" table is replaced by this one), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
