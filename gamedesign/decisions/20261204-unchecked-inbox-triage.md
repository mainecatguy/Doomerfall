# 2026-12-04: Unchecked inbox triage (16 inbox items plus questsfull r3)

Source: `work/questions-unchecked.md` as of 2026-12-04, plus
`work/agent-reports/triaged/20261203-150901-r3-questsfull.md`. Answer pass, then this challenge pass (product owner's
second pass). Verdicts below are the final ones, after the challenge.

## Not design questions, or already settled (no owner question)

1. **Ledge rims in `exact_parity.py`** (192732-r1-dungeonshape). Not design: how a test groups its samples is
   engineering. Already built: the player-collision card lists "Ledge rims and other body-shape groups that
   `exact_parity.py` now reports separately". Owner 2026-12-04: "we adapt the character shape to fit them". Owner,
   batch 6: "only raise collision trade-offs that trap the player or make the game unplayable."
2. **Ramps under low ceilings** (203416 r2-r4). **Owner decided** 2026-12-04
   ([details](20261204-adapt-player-not-meshes-owner.md)): "We cannot ever compromise the meshes themselves"; the
   player's floor height follows the body's centre, only on Daggerfall maps.
3. **Re-sign in to Unity** (203417-r2, 205258-r1). Ops, not design. The license preflight is merged (integration
   bf4e7a67) and AGENTS.md says "no signing in, no manual activation ... report BLOCKED". The build recheck of
   agent/bugfix-20261203-203417 is the Manager's.
4. **Apply the two license patches** (221301 r1/r2). Done in bf4e7a67 ("Apply the Unity license preflight to
   quiet_run and note it in AGENTS.md Building").
5. **Move Unity_lic.ulf aside for a retry test** (221301-r2, 224201-r1). A machine-permission request, not design;
   AGENTS.md says "no ULF edits". Default stands. Only the owner can grant it; the Manager raises it as an ops request
   only if retry evidence is needed.
6. **Forcing the work roll and quest draw** (150901-r3-questsfull). Test method for a card's acceptance, not design;
   either proof builds the same game (test hooks behind a flag are allowed by AGENTS.md). The Manager decides. Its
   flowHold harness oversight belongs in the oversights triage.
7. **Old in-dungeon saves after exact shape became default** (212523-r1). **Follows clearly:** accept the loss. Owner,
   2026-12-02: "We don't need save compatibility with old versions. We are in pre-release."
8. **Plain Daggerfall load details** (plainload, 2026-11-24). **Not determined**, not raised now: it belongs to the
   low-priority backlog item `convert-daggerfall-save`, which the owner has not scheduled.

## Owner questions or confirms

9. **Soul Bound forced powers on guns** (223505-r1). **Not determined** (downgraded from Leans). Owner 2026-12-03:
   "Enchantments that do nothing on guns are hidden from guns in the item maker." That is about the maker's offer list;
   forced powers come with the soul and add no enchantment points, so the rule does not plainly cover them. One-line
   confirm. Weak lean: drop the forced power on guns.
10. **Quest teleport failure wording** (231855-r1). **Leans:** "The teleport fails. You remain where you were." is
    fine; owner: "Quest teleports get a short message too." Player-visible, so not decided as minor. Challenge note: the
    quest carries on as if the player had been teleported, which may leave a quest stuck; that is an oversight for the
    Manager, not a wording question.
11. **Main quest levels** (mainquestlevels). (a) **Leans:** repeat visits keep the first-visit level; the owner
    approved the table as built ("these are it"), and a place has one fixed level. (b) Strict Humanoid at Privateer's
    Hold: **Owner decided** 2026-11-26 (plain Former Humans only). Humanoid-against-humanoid Civil War: **Leans** fine
    (challenge: "Civil War friendly fire is fine" was about hitscan friendly fire, so it only weakly supports this; nothing
    forbids it). Strict theme for other humanoid dungeons: **Not determined.**
12. **Block saves during an area desync** (secretary line 120). **Deferred:** saving without desyncs is milestone
    hurdle 3 and Daggerfall owns saves. Low priority: 0 desyncs in 79 entries.
13. **Reflex list on the summary sheet** (newstart). Still current: no later work found; the summary sheet still uses
    `ReflexPicker`. **Leans:** keep the visible locked list, since a Daggerfall menu "looks like Daggerfall"; the
    texture-pack argument against painting over is weak (an overlay could be replaceable too).
14. **Monsters on moving action platforms** (encounter placer, 2026-11-24). Still listed as "known open" in later notes;
    no backlog item. **Leans** escorts avoid action platforms (a monster stranded by a floor dropping away; World logic);
    leaders **Not determined.** Owner 2026-12-03: quests "must always be completable" makes a stuck quest leader matter.
    Not checked whether the exact-shape converter changed these platforms.
15. **Civil War local war rooms** (civilwar). **Not determined** (downgraded from Leans): card 6 deliberately left
    united dungeons as before, and no owner rule covers these rooms. Weak lean: rig them with their own TID pair; the
    safe list question is open.
16. **Fullscreen or windowed** (cleanlaunch). Still current: `scripts/play/install.py` still passes
    `+vid_fullscreen 0`. **Not determined;** weak lean: follow Doom's saved Options setting after the first launch.
17. **Solid flats** (flatcollision). **Leans** solid for large floor-standing objects (World logic: "nothing happens that
    makes no physical sense"; open doors were made solid for feel). Challenge: the World logic line is general, so it
    does not strike "keep passable"; solid props can also trap the player in tight spots. Owner picks the list.
18. **Expanded Inventory in the trade window, scroll bars** (expandedinv). **Not determined;** fits backlog
    `rethink-inventory`.
19. **Ammo amounts** (ammosize). (a) Shop pack sizes: **Not determined** (economy; the owner's rule covered pickups).
    (b) Monster-dropped ammo at half: **Leans** keep, as stock UZDoom (challenge: the owner's "stock Doom's amounts"
    was about tier pickup size, so this is weak).
20. **Look labels on piles and doors** (looklabel). **Not determined;** the floor-gun decision covers guns only.

## Flags

- Batch 6's "only raise collision trade-offs that trap the player" and the 2026-12-04 player-collision rule are in no
  topic file found by search.
