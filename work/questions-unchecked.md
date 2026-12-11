# Unchecked questions (note taker's inbox)

The note taker appends new design questions from agent reports here (append only; one item per question, with source
run ids, context and options; a repeat question gets its source added to the existing item). The Product Owner filters
this inbox into [`work/questions.md`](questions.md): settled items go to `gamedesign/decisions.md` (or are dropped),
still-open ones get a line in `work/questions.md` and a file in `work/questions/`, and each item is then removed from
here. Keep this file empty apart from new arrivals. Last emptied 2026-12-06 (log: `gamedesign/decisions/20261206-inbox-triage-batch-a.md` and `-b.md`).

- [20261206-191052-r1-materialtint] Material tint speed: in-engine conversion is about 40% over target. Compile dd_tint_core.cpp with AVX2, or leave it for materialtint 03?
  - Options: compile with AVX2 (exact output, but UZDoom needs a CPU check or two code paths for CPUs without AVX2); leave for materialtint 03
  - Context: BFG 43 ms against 30 ms target, Storm Uzi about 230 ms against 160 ms. The prototype was compiled with AVX2. Card 02.opus.runtime-tint.
- [20261206-191052-r1-materialtint] Material tint: equipping a gun whose frames were never converted in advance (bought in a shop or a quest reward) blocks until the whole set is done. Acceptable, or should Daggerfall also send a prefetch when a gun enters the inventory and when a save loads?
  - Options: accept the block; add a prefetch on inventory add and on save load
  - Context: about 0.4 s for the Storm Uzi on the dev machine, including reading its source images. Card 02.opus.runtime-tint.
- [20261206-191338-r1-demo] Footsteps follow Daggerfall's place rule, so every dungeon floor sounds like stone (including dirt caves) and every building interior like wood (including carpet). Do you want soft steps on dirt caves and similar floors?
  - Options: keep Daggerfall's rule for the demo (agent leaning); or add a table of which Daggerfall floor textures count as soft (later work)
  - Context: converted floors keep Daggerfall texture numbers, so a table is doable later. Card 03.opus.footsteps-by-ground.
- [20261206-191338-r1-demo] Daggerfall plays no footsteps while riding a horse or cart, but Doom's new footsteps do not know the transport mode, so a mounted player would hear walking steps. Should mounted travel be silent or play a hoof/cart sound?
  - Options: silent as in Daggerfall (agent leaning, small follow-up card); hoof/cart sound
  - Context: Card 03.opus.footsteps-by-ground.
- [20261206-212133-r1-demo] Skills menu drops a skill's perk text to half size when its four perks do not fit the perk box at full size (Automatics, Pistols, Shotguns run past 400 characters). Is half-size perk text readable enough at the usual screen size, or should the perk box scroll at full size?
  - Options: half-size text (current); scroll the perk box at full size
  - Context: Card 06.opus.skills-menu-daggerfall-look. The creation screen's attribute notes already use half size.
- [20261208-050421-r1-materialtint, 20261208-050421-r7-materialtint, 20261208-120154-r2-materialtint] Material tint: the recolour check flags 1,401 tinted frames that change less than 5% of their pixels. The engine matches the accepted Python method on all of them. Is that acceptable, or should the method change for any of these groups?
  - Options: accept as is; change the method for some groups
  - Context: groups are scope overlays ZOOMA0/ZOOMB0 on 41 guns, mostly-glow energy guns (High Power Plasma Rifle 413 frames, QPL/QNP1 sets), Death's Gaze (128), Demolition Ammo pistols, Nanomachic Armament Generator (112), and single flash frames. List in D:\dev\DoomDaggerfall-build\tint-port\recolour\flagged.txt, one sheet per gun beside it. Card 04.opus.exact-port.
- [20261208-120154-r1-materialtint, 20261208-120154-r2-materialtint] Material tint, RLNanomachicArmamentGenerator: four wide frames (NA11H0-NA11K0, 366 px) reach past the 320x200 canvas of the Python reference, which makes the off-canvas part transparent, while the engine tints the whole sprite. Keep the engine as is, or clip to match the reference exactly?
  - Options: keep the engine as is (agent leaning); clip to match the reference (one-line change)
  - Context: 4924 differing alpha pixels per material, the only difference left over all 219 guns; colour is identical inside the canvas. Clipping would cut these frames at x=320, which shows on widescreen, while the Iron version stays whole. Card 04.opus.exact-port.
- [20261208-141947-r1-materialtint] Material tint cache: should the game fill the tint cache for every gun in the background on first run, or keep filling it as guns appear?
  - Options: fill all guns in the background on first run; fill as guns appear (current)
  - Context: a full fill takes about 45 s of worker time plus reading every gun's sprites on the game thread, a little each frame. Filling on sight, a gun's first material costs about 0.15 s (BFG 9000) to 0.6 s (Storm Uzi) the very first time and 0.09 to 0.24 s in later sessions. Card 06.opus.speed-targets.
- [20261208-141947-r1-materialtint] Material tint speed: may the converter use two worker threads?
  - Options: two workers; keep one worker
  - Context: frames are independent, so two workers would roughly halve times and bring Daedric under target (Storm Uzi about 85 ms against 160, BFG 9000 about 17 ms against 30), at the cost of a second core while frames convert. With one worker Daedric stays just over (BFG 31-35 ms, Storm Uzi about 170 ms). Card 06.opus.speed-targets.
- [20261208-141947-r1-materialtint] Material tint cache size: is it worth storing each gun's whole prepared frames on disk, so a gun seen in an earlier session colours as fast as one already in memory?
  - Options: store prepared frames on disk; keep the current cache
  - Context: a first material would take about 30 ms (BFG) and 170 ms (Storm Uzi) plus the file load, instead of 86 and 240 ms. Disk cost is about 19 MB for the BFG 9000 and 96 MB for the Storm Uzi, perhaps 3-5 GB for all guns unless packed; the current cache is 104 MB for all guns. Card 06.opus.speed-targets.
- [20261208-221208-r1-bugfix] Should the playercollision-01 centre-of-body floor rule be merged before the open 54-or-56 body height question is settled? The Privateer's Hold stairs bug (stuck at the doorway at the foot of the stairs beside the New Game start unless crouching) stays in integration until that card merges.
  - Options: none given
  - Context: the card's build passes this spot at the current body height of 56, so the spot does not depend on the 54-or-56 question. Card: work/refinement/playercollision-01. Run card: b1.opus.privateers-hold-stairs-door.
- [20261208-232553-r3-bugfixb] Do you know of any machine state (display sleep, GPU/driver, Unity license/Hub, shared PlayerPrefs) that stops Daggerfall's UI texture reaching Doom when the display is off overnight? The bridged New Game test stage went solid black after about 00:10 on 2026-12-09.
  - Options: none given
  - Context: card starting-gun-energy-weapons. Stage review\startgun-energy (from review\death-masks). Driver hangs on a message box after race select, on private and user desktop, also with the old Daggerfall assembly. Character creation rendered normally until 23:56. Restoring saves, test.ini and settings.ini did not help. See work/notes/20261208-232553.md.
- [20261209-174109-r1-questsfull, 20261209-174109-r10-questsfull, 20261209-174109-r11-questsfull, 20261209-174109-r12-questsfull, 20261209-174109-r2-questsfull, 20261209-174109-r3-questsfull, 20261209-174109-r4-questsfull, 20261209-174109-r5-questsfull, 20261209-174109-r6-questsfull, 20261209-174109-r7-questsfull, 20261209-174109-r8-questsfull, 20261209-174109-r9-questsfull] Should the house size limit on quest leaders also cover height, or only radius (under 64, smaller than an Arachnotron)?
  - Options: radius only (current); radius and height
  - Context: the Daedra Lord's leader, the Cyberdemon, has radius 40 but height 110, so by radius alone it may lead inside a house, though the owner's example called the Daedra Lord too big. A Cyberdemon that does not fit under the ceiling at its marker is already swapped for a smaller monster. Card 02.opus.quest-leaders-and-packs.
  - Possibly answered by decisions.md 2026-12-06 [quests][encounters] (decisions/20261206-house-quest-leaders-smaller-owner.md)
- [20261209-174109-r1-questsfull, 20261209-174109-r10-questsfull, 20261209-174109-r11-questsfull, 20261209-174109-r2-questsfull, 20261209-174109-r3-questsfull, 20261209-174109-r4-questsfull, 20261209-174109-r5-questsfull, 20261209-174109-r6-questsfull, 20261209-174109-r7-questsfull, 20261209-174109-r8-questsfull, 20261209-174109-r9-questsfull] Should the Giant Scorpion's quest leader stay the Spider Mastermind (46 points) or become the Nightmare Arachnotron (18.6 points)?
  - Options: Spider Mastermind (current); Nightmare Arachnotron
  - Context: the plain Spider gets the Arachnotron. The leader is bought first and may overspend, so a big leader at low levels stands alone with no followers; in the test dungeon the Giant Scorpion's pack was a single monster. Card 02.opus.quest-leaders-and-packs.
  - Possibly answered by decisions.md 2026-11-28 [hud][quests][melee] (quest leaders are a fixed close Doom match per Daggerfall enemy type) and decisions/20261206-quest-leader-overspends-owner.md
- [20261209-223300-r1-invisible, 20261209-230913-r1-invisible] Should the DRLA Nightmare Imp (RLNightmareImp), which fades to 10% opacity while unseen and is dim (10-40%) for about half a second after you round a corner, stay as is, or be forced fully visible on Daggerfall maps?
  - Options: keep it (agent leaning); force it fully visible (one-line data change, but then VampireHaunt draws plain Imps and Spectres)
  - Context: it snaps fully visible when it attacks or is hurt, and is fully visible after about 1.5 s. VampireHaunt relies on it. Card 01.sonnet.remove-invisible-enemies.md; handler in mods/doomerfall/src/zscript/DoomerfallNoInvisible.zs.
  - Possibly answered by decisions.md 2026-12-06 [encounters][monsters] (decisions/20261206-no-invisible-enemies-owner.md: anything that cloaks to near-zero visibility never spawns; partly visible ones stay)
- [20261209-223238-r1-heat] Weapon heat tuning: is max heat a hard cap or the heat reached after 15 s with heat climbing past it; does cooling run at the same speed as heating, 2x slower or 3x slower; and what max heat should each weapon class have? Optionally, is the shimmer strength right?
  - Options: (1) hard cap (1-hard-cap.bat) or climb past max (2-climb-past-max.bat); (2) cooling same, 2x or 3x slower (3-/4-cool-*.bat, 5-climb-cool-2x-slower.bat); (3) proposal pistol 100, shotgun 150, rifle/precision 175, explosive 200, automatic 250, energy 300, or 6-hotter-max-heat.bat with shotgun/rifle 200, explosive 250, automatic 300, or per-gun values; shimmer: compare 7-stronger-shimmer.bat
  - Context: presets to play are in D:\dev\DoomDaggerfall-loop\review\weapon-heat; work/notes/20261209-223238.md lists what each .bat sets. Picks become the CVARINFO defaults and the .bat files are deleted. Backlog work/backlog/weapon-heat-shimmer.md; card 01.opus.weapon-heat-prototype.md.
- [20261209-230913-r1-invisible] Colourful Hell's AbyssLSoul2 only cloaks rarely (after a random jump, 4-8 in 256 per chase loop, while unseen), and never cloaked in the in-game check. Keep it blocked as invisible, or allow it back because the cloak is rare?
  - Options: keep it blocked (current state); allow it back
  - Context: it teleports onto the player so it never left sight in testing. Forced into its Hide state it stayed at alpha 0.20 and flattened for 7 s even in plain view. Card 02.opus.clean-blocked-monster-definition.md.
  - Possibly answered by decisions.md 2026-12-06 [encounters][monsters] (decisions/20261206-no-invisible-enemies-owner.md: anything that cloaks to near-zero visibility never spawns)
- [20261209-230913-r1-invisible] Colourful Hell's BlackSpectre2 (translucent 0.45), kept as not invisible, dipped to alpha 0.12 in 21 of 89 samples. Should it be added to the blocked list?
  - Options: add it to the blocked list; keep it
  - Context: the same run also measured the DRLA Nightmare Imp at alpha 0.10 while unseen, taking about 1.5 s to fade in once seen (see the Nightmare Imp item above). Card 02.opus.clean-blocked-monster-definition.md.
  - Possibly answered by decisions.md 2026-12-06 [encounters][monsters] (decisions/20261206-no-invisible-enemies-owner.md: near-zero visibility never spawns; partly visible ones such as Spectre fuzz stay)
- [20261210-204903-r1-heat, 20261210-204903-r2-heat, 20261210-204903-r3-heat] Steady heat shimmer strength (heat 02 follow-up 2): the shimmer now sits on the gun, but the steady ripple from the heat 01 table is faint on screen, especially over dark walls. Should the steady ripple be stronger?
  - Options: keep the table; double it (agent leaning: 2x ripple keeping the table's shape, dd_heat_shift_scale 2); or give a new value for 100% visible
  - Context: the table is 1.3 px at 30% visible up to 2.7 px at 200%, at 720p. Pixels changed by more than 16/255: Stealth Rifle at about 150 heat about 400, Hyper Blaster at 154 only 34, Minigun at max 1,200-1,380; one shotgun or rocket puff 1,500-9,600. Compare `review\heat-02\play-shimmer-2x.bat` with `play.bat`. The heat 01 item above (20261209-223238-r1-heat) also asked optionally about shimmer strength. Card 02.opus.per-gun-heat-test-batch.md.
- [20261210-204903-r3-heat] Should the metal-mask and muzzle work from the weapon-heat backlog card (a muzzle point per weapon frame) move to todo now, or is the gap accepted for now?
  - Options: move the muzzle-point work to todo now; accept the gap for now
  - Context: the heat puff sits at the middle of the gun sprite's top edge, which works for most guns, but the Anti-Materiel Rifle's large sprite hides most of the puff (546-849 px over 16/255, below the Minigun). Moving every puff to mid-screen or higher made other guns worse (Shrapnel Cannon 9,618 to 3,892 px). Backlog work/backlog/weapon-heat-shimmer.md; card 02.opus.per-gun-heat-test-batch.md; work committed as bb2457fc.
- [20261210-220717-r1-heat] Heat puff pulse strength (heat 02 follow-up 4): the smallest pulses match the steady shimmer at heat 80, which is nearly invisible on screen. Is play.bat's default right, or should it be stronger?
  - Options: keep play.bat; make play-pulse-2x.bat's strength the default; or raise dd_heat_pulse_heat_small above 80
  - Context: on E1M1 the steady shimmer at heat 80 (30% visible) changes 0 pixels, so the Combat Shotgun's puff peaks at 162 changed pixels against 1,216 for a max-heat Minigun. Compare in review\heat-02. Related to the steady-shimmer strength item above (20261210-204903). Card 02.opus.per-gun-heat-test-batch.md.
- [20261210-220717-r1-heat] Nuclear Onslaught heat: heat now shows only on the gun that is firing, but both guns share one heat number, so after a clip swap the built-up heat appears on the newly raised gun. Acceptable, or should each of its guns keep its own heat?
  - Options: accept one shared heat number; give each gun its own heat (a bigger change: two heat rows for one weapon)
  - Context: heat shimmer is drawn only on the firing gun since heat 02. Card 02.opus.per-gun-heat-test-batch.md.
