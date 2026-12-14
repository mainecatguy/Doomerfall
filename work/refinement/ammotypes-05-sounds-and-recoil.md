# Each ammo sounds different, and Dwemer kicks

Priority: critical
Feature: Ammo and ammo tiers
Order: 5
Held: the owner is working out the sounds with the F14 session, in a listening tool
Summary: each ammo changes the gun's own shot: volume, pitch and bass. Dwemer adds recoil.

**On hold (owner).** Draft, not approved. Model: opus. Lane: `ammotypes` 05.

**Waiting on:** the owner finishing the sounds with F14. The settings they choose replace the sound table. After that it can run next to any of
the others.

Apply the table in `work/notes/20261213-ammo-types-proposal.md`, "Sound", to the gun's own firing sound. If the engine can't change bass and treble while playing, say so in the
notes and use volume and pitch only. Dwemer kicks the view up about 2 degrees more than normal. The table and the 2 degrees are the
flash-layers session's proposal. The owner has not commented on them and will judge the result by ear.

Owner's words (2026-12-13):
- "Additionally these should alter the sound effect. For example, black powder should sound a bit deeper, with the base amplified,
  and/or slower. Most should be smaller alterations with raises or lowering the pitch."
- "Dwemer is a very hot one with noticeable recoil."

Further clarification (2026-12-13): "Sounds you don't necessarily have the ability to do much more than maybe a few knobs - volume and
pitch and maybe a little else. so don't prescribe anything you can't do also silver wouldn't sound "clean" Daedric would be loud and
not a "rush of fire" sound. In general they all need to be gunshot sounds.You absolutely cannot play the sound every few shots."

On hold (owner, 2026-12-13): "Sound actually needs to be sounds I can listen to and preview, not gameplay changes. Those aren't ready. I need to check how this is. We need to basically create an editor and then I can play the sound of all weapons + material combinations. Maybe we could have the tool play the transformed, extracted wave file. But for now this needs to be a tool level implementation. Go ahead and actually send this off to F14 to work on, a prototype for testing the sounds, rather than taking a laned task for orchestrator. Sounds meanwhile will be placed on hold until I'm done working with F14."

Done when:
- Every shell and bullet gun's shot changes with the loaded ammo, on every shot. Regular ammo, reloads and other gun sounds are
  unchanged.
- Dwemer shots kick the view up by that amount, and no other ammo adds any kick.
- The notes give the owner a short list of guns and ammos to listen to.

Links: `work/notes/20261213-ammo-types-proposal.md` (numbers), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
