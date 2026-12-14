# Black Powder: how to fix the odd guns (proposal, 2026-12-14)

Research only; nothing in the game was changed. Case numbers are from the review,
[`20261214-034834.md`](20261214-034834.md). Case 1 (Doom's own Pistol and Chaingun) is being fixed separately.

## In short

- **Most of the cases come from our own pause code, not from DRLA's guns.** One rework of that code fixes 2, 5, 6, 8, 9
  and 11, and the Longhorn part of 10, with no per-gun tables.
- **Where it goes:** one class in our own mod (`DoomerfallPowderPause` in `DoomerfallAmmoBullets.zs`). No engine
  changes and no changes to DRLA's files.
- **Size: small to medium, about 60 changed lines.** About 35 cover the ordinary guns (small). About 25 are only for
  dual-wield guns (medium, because each hand runs by itself).
- **Two cases wait for your answers:** the Miniguns (3) and the guns that fire faster than Regular (4 and the Beretta in
  10). Each adds 0 to about 10 lines.
- **I tried it.** A throwaway copy of the mod ran in the game on 24 DRLA guns: the odd ones plus ordinary ones for
  comparison. The results are below. The copy is deleted.

## The recommended approach

Six small corrections to the same pause:

1. **Forget the trigger after every shot.** The pause marks the gun as "still firing" to see when its animation ends,
   and sometimes forgets to clear the mark. The next shot then skips the whirr. (1-2 lines: case 2)
2. **Hide the button that fired.** Today only Fire is hidden during the rest, never AltFire. (3-4 lines: case 6)
3. **Let a one-round gun finish its reload, then rest.** A reload normally ends the pause. These guns reload after every
   shot, so they never rest. (2-3 lines: case 5)
4. **Let a held trigger fire again** when the gun itself would have fired again. (2-3 lines: case 11)
5. **Remember a trigger pull made during the rest** and fire it when the rest ends. (6-8 lines: case 8)
6. **Dual-wield guns:** hide DRLA's own left and right trigger signals during the rest, hold back every pellet of a
   volley, let each hand fire once per cycle, and don't replay the raise animation. (about 25 lines: case 9 and the
   Longhorn in 10)

**Measured with the trigger held** (35 tics = 1 second):

| Gun | Regular | Black Powder today | With the fix |
|---|---|---|---|
| Minigun | every tic | every 2 tics | whirr, shot, stop: every 50 tics |
| Gatling Gun | every 4 | every 20, rests of 16 and 4 in turn | every 32, even |
| Autocannon | every 37 | every 37 | every 74 |
| Anti-Materiel Rifle | every 58 | every 58 | every 116 |
| Widowmaker AltFire | every 18 | every 18 | every 36 |
| Storm Uzi, left hand | every 3 | every 13, raise animation replayed | every 6 |
| Longhorn with Nano pack, left hand | every 23 | shots leak through the rest | every 46 |
| Nanomachic Armament Generator | fires while held | one shot, then nothing | every 6 |

**Risk to other guns: low.** These guns kept the same held rate: DRLA's Pistol, Chaingun, High Power and Bulletstorm
Chaingun, Battle Rifle, Uzi, Stealth Rifle, Hunting Revolver, Jackal, plain Longhorn and Beretta, and the four Burst
Cannons.
- Remembered trigger pulls (5) affect every gun by design.
- The Minigun family's Sniper versions may become more accurate, because every shot now counts as a first shot.

**Other mods and standard WADs:** the pause only runs after a Black Powder shot. DRLA's trigger signals are looked up by
name, so without DRLA that part does nothing. I did not run the prototype without DRLA.

## Each case

| Case | Cause | Fix | Size | In the shared fix? |
|---|---|---|---|---|
| 2. Minigun fires almost at full speed | The leftover "still firing" mark skips the whirr | Correction 1 | Tiny | Yes |
| 3. High Power and Demolition Ammo Miniguns: full whirr for each shot | Nothing is broken; this is the pause as designed | Your decision | 0 to ~10 lines | After 2 all three Miniguns match |
| 4. Burst Cannon Chaingun is faster than Regular | The cycle is cut at the burst's second bullet, which skips the gun's long recovery | Your decision | 0 to ~10 lines | Optional extra |
| 5. Autocannon, Anti-Materiel Rifle: no slowdown | They really reload after every shot, and a reload ends the pause. (The review guessed the rounds only moved between counters.) | Correction 3 | Tiny | Yes |
| 6. Widowmaker AltFire: no slowdown | Only the Fire button is hidden | Correction 2 | Tiny | Yes |
| 7. Gatling Gun: uneven rests | Same as case 2 | Correction 1 | None extra | Yes |
| 8. Trigger pulls during the rest are lost | The trigger is hidden | Correction 5 | Small | Yes, can be left out |
| 9. Storm Uzi: odd rhythm | DRLA fires each hand from its own signals, which the pause does not hide. Returning it to idle replays the raise animation | Correction 6 | Medium | Yes, can be a second step |
| 10. Beretta with Power, Technical or Nano | Same as case 4. The test had switched the gun to burst fire; the packs are not the cause | Your decision | With case 4 | Optional extra |
| 10. Longhorn with Nano | Dual-wield, as in case 9. Also, only the first of a volley's six pellets was held back | Correction 6 | With case 9 | Yes |
| 10. Mysterious Magnum with Nano | Probably no fault, see below | None | None | No |
| 11. Nanomachic Armament Generator: one shot, then nothing | The pause asks for a fresh trigger pull, which this gun normally doesn't need | Correction 4 | Tiny | Yes |

## Not worth fixing

- **Mysterious Magnum with Nano.** The gun picks a random firing mode, and the two test runs got different ones, so the
  counts can't be compared. In its ordinary mode it behaves (10 tics Regular, 20 Black Powder).
- **Plasma modes of such guns.** A projectile can't be held back without removing it after it is fired. The rest after
  it still works.
- **Nanomachic Armament Generator firing nothing in its first Regular test.** It first has to create itself; this is
  how DRLA's gun works.
- **A single tap on a dual-wield gun.** The fix makes its rest too long: the next Storm Uzi shot came after about 2
  seconds. DRLA gives no clean sign that the hand has finished. Improving it would take separate timing for each hand
  (medium).

## Alternatives considered

- **A table of rests per gun.** Simple to understand, but DRLA has 79 bullet guns and hundreds of mod-pack settings,
  and other mods' guns would get nothing.
- **Changing DRLA's guns.** Many large edits that would break with each DRLA update.
- **An engine timer that blocks firing.** It would also have to understand DRLA's dual-wield signals, and it adds to
  our engine changes for no gain.
- **Counting every gun to its idle frame.** Already tried when the pause was built: it made Pistols 2.7 times and the
  Chaingun 3 times slower.

## What needs your decision

1. **How should the Minigun behave with Black Powder?** The shared fix makes all three versions do "whirr, one shot,
   stop", one shot every 1.4 seconds. What other answers would cost:
   - Keeping that: nothing more.
   - Whirr once, then spaced shots while held: about 5-10 lines, plus a number for the space between shots. The
     Minigun fires every tic, so it has no useful shot length to copy.
   - Whirring each time, but with a rest that doesn't count the whirr: about 5 lines.

   The last two are estimates and were not tried.
2. **May Black Powder ever make a gun fire faster than Regular Bullets?** Today two do. The Burst Cannon Chaingun fires
   every 4 tics against an average of 7.3. The Beretta in burst mode fires every 6 against 6.3.
   - If yes: nothing to do.
   - If no: let the whole burst play with only its first bullet firing, about 5-10 lines. Tried: the Burst Cannon
     Chaingun then fires every 23 tics and the Beretta every 20.
   - As tried, the "no" rule also changes other guns. The Chaingun goes from 8 to 9 tics and no longer visibly stops,
     the Minigun goes from 50 to 27, and the other three Burst Cannons fire one bullet per burst, where today they
     fire three and then rest. Limiting it to the two fast guns would need a way to tell bursts apart, which I have
     not worked out.
3. **What should happen when the player pulls the trigger during the rest?** Today the pull is lost.
4. **For guns that reload after every shot, how does the reload count toward the rest?** The tried version rests after
   the reload for as long as the shot and reload together, so the Anti-Materiel Rifle fires every 3.3 seconds. Either
   way it is a few lines.

## How it would be tested

- The existing review tool (`tools/ammobullets/powder_review.py`) on a short gun list: the odd guns plus about ten
  ordinary ones. This takes about 10 minutes, against over 2 hours for the full review. It needs a small "only these
  guns" option.
- Check that held guns rest evenly, ordinary guns keep today's rate, and no held-back shot costs a round.
- Add what the tool misses today: both hands fired together, right-hand ammo refilled between tests, and the base Doom
  set without DRLA.
- One full overnight review before it is called done.
- For the owner to play: the Minigun's and Gatling's feel, remembered trigger pulls, and the Storm Uzi's look.

## Not verified

- Both hands of a dual-wield gun fired together, and dual-wield guns fired from real buttons. The test sets DRLA's
  signals itself.
- Whether a held-back right-hand shot gives its round back. The refund only counts the main magazine, so it may not.
- The right hand with the Nano pack. Its magazine was probably empty when the Black Powder test began.
- The Jackal's dual-wield form, the Beretta with Technical or Nano in the prototype, and the Sniper Miniguns' accuracy.
