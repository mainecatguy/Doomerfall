# Each ammo sounds different, and Dwemer kicks

Priority: critical
Feature: Ammo and ammo tiers
Order: 5
Held: the owner set the sounds with F14; waiting for the owner to say they are done there, and for the Dwemer recoil
Summary: each ammo changes the gun's own shot: volume, pitch, bass and treble. Dwemer adds recoil.

**On hold (owner).** Draft, not approved. Model: opus. Lane: `ammotypes` 05.

**Waiting on:** the owner saying they are done with F14, and how strong Dwemer's recoil is. After that it can run next to any of the others.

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
| Ebony Black Powder (bullets) | 160% | 0.69 | +9 dB | 0 |
| Daedric | 140% | 0.81 | +6 dB | 0 |

The owner set these by ear in F14's sound tool. Bass and treble are F14's starting numbers, which the owner heard and left alone. Bass is
everything below 200 Hz, treble everything above 3000 Hz, and lower pitch also plays slower.

**Known problems, from F14:**
- The engine doesn't play a sound above 100% volume, and most guns already play at 100%.
- It has no bass or treble control for a single sound. F14's untried idea is to make changed copies of the sounds when the game loads.
- Nearly all the firing sounds are recorded close to maximum, so a louder or bassier copy distorts unless it gets spare room. Black Powder is
  the worst case.

**Dwemer recoil:** the view kicks up more than normal. How much is still open; the proposal's 2 degrees has had no answer from the owner.

Owner's words (2026-12-13):
- "Additionally these should alter the sound effect. For example, black powder should sound a bit deeper, with the base amplified,
  and/or slower. Most should be smaller alterations with raises or lowering the pitch."
- "Dwemer is a very hot one with noticeable recoil."

Further clarification (2026-12-13): "Sounds you don't necessarily have the ability to do much more than maybe a few knobs - volume and
pitch and maybe a little else. so don't prescribe anything you can't do also silver wouldn't sound "clean" Daedric would be loud and
not a "rush of fire" sound. In general they all need to be gunshot sounds.You absolutely cannot play the sound every few shots."

On hold (owner, 2026-12-13): "Sound actually needs to be sounds I can listen to and preview, not gameplay changes. Those aren't ready. I need to check how this is. We need to basically create an editor and then I can play the sound of all weapons + material combinations. Maybe we could have the tool play the transformed, extracted wave file. But for now this needs to be a tool level implementation. Go ahead and actually send this off to F14 to work on, a prototype for testing the sounds, rather than taking a laned task for orchestrator. Sounds meanwhile will be placed on hold until I'm done working with F14."

The sounds, as F14 passed it on (owner, 2026-12-13): "Here are numbers I was satisfied with. That being said this was great. Go ahead and write these numbers up for sounds and send them back to PO"

Done when:
- Every shell and bullet gun's shot changes with the loaded ammo, on every shot, and matches the table. Regular ammo, reloads and other gun sounds are
  unchanged.
- Dwemer shots kick the view up by that amount, and no other ammo adds any kick.
- The louder ammos really are louder than Regular, and none of them distorts. The notes give the measurements.
- The notes give the owner a short list of guns and ammos to listen to.

Links: `work/notes/20261213-ammo-sounds-owner-numbers.md` (F14's write-up) and the sound tool in `tools/ammo_sounds`, both on branch `material-tint-f14` at
commit ba392103, not merged yet; `work/notes/20261213-ammo-types-proposal.md` (its "Sound" table is replaced by this one), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
