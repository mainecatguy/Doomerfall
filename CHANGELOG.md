# Changelog

What is done on the project, newest first. Agents do not need to read this unless a task asks them to. Details live in `work/notes/`, and planned work lives in `work/backlog.md`.

## Current state

- **Current game:** run `D:\dev\DoomDaggerfall-loop\play\play.bat`, then choose New Game. It is built from `integration` at `8c493d1c` (2026-12-14); the version before it is in `D:\dev\DoomDaggerfall-loop\play-backup-20261214`. Rebuild it with `python scripts/play/install.py` (copying a newer build there needs the owner's OK).
- **Integration:** `e9fbdba5` (2026-12-15). The sections below say what each merge added.

## 2026-12-15

- New Extraction Playtest mode, ticked in a Special flags window when the launcher starts: death is a 3-second blackout with no death menu, and you wake in the City of Daggerfall (or a homebase set with U in a peaceful town) with full health, the same skills, and nothing but quest items (no gold). As built, the death also destroys the wagon, bank gold, houses and ship, which the owner has since rejected (queue/extractioninv/01, not yet built). In a game, manual saving and loading are refused except Save and Exit and DEV: FORCE SAVE (a test option), and only two autosaves are kept; enemies you killed stay dead. After a death with no gold, Daggerfall refuses fast travel. Checked by paired tests (38 of 38), not played by hand; keeping a quest item was not tested. The bridge changed. ([notes](work/notes/20261215-164314.md), [tested run](work/notes/20261215-172803.md))
- In Extraction Playtest mode, entering a dungeon by its door puts you at a fixed spot deep inside, always one that can walk back to the entrance without a locked door (in five dungeons, 30% to 60% of spots could not); a door that a lever opens counts as open, which is not handled. Monsters can be right beside that spot; in the test the player died within seconds in Privateer's Hold. Checked in Doom alone (all five dungeons); the paired game was checked once, for one dungeon's log line. ([notes](work/notes/20261215-171109.md), [paired run](work/notes/20261215-172803.md))
- In Extraction Playtest mode, the dungeon start spot is now the first fixed spot with no enemy within 10 feet. If none of 256 spots is clear, the enemies within 10 feet of the usual spot are killed before you arrive (a real death: their items drop, nobody gets credit, and quest foes are not spared yet). Entry shows the loading frame a moment longer (1-2 tics). The spot search took 15-32 ms per entry in the test map with 14k monsters. Checked in Doom alone in five dungeons, and in the paired game (6 of 6 checks passed; Privateer's Hold used its third spot); the kill fallback was only seen in Doom alone. The bridge changed. ([notes](work/notes/20261215-181455-extractionstart.md))
- The Extraction Playtest flag now belongs to each game: a character made with it keeps the mode when loaded from a launch without the flag, and a game made without it stays normal when loaded with the flag on; a plain Daggerfall save loads without it (not tested in the game). Saves from the earlier mode's separate folder no longer show in the Load menu. Checked by paired tests (11 of 11, 12 of 12, 39 of 39), not played by hand. The bridge changed. ([notes](work/notes/20261215-175618.md))
- In Extraction Playtest mode, death now takes only what you carry: your items are lost, and so is your carried gold (the card's reading of the owner's "inventory, not possessions", not confirmed by the owner), but your horse, wagon and its load, bank balance, houses and ship stay yours (in the test: 12,345 bank gold kept, 5,777 carried gold lost). Checked by a paired test (36 of 36), not played by hand; keeping quest items and deed items was not tested, and the test house was a fake record in the bank data, not a built house. ([notes](work/notes/20261215-181455.md))
- Process tool only: FlowCards card 06 is closed: a backlog card that other cards link to can move into Least Concern with the links still working, and a Least Concern card sent to Refinement now returns its new path. Nothing in the game changed. ([card](work/queue/flowcards/done/06.opus.least-concern-links.md))

- Process tool only: FlowCards cards now carry a conversation thread the agent can reply to, and a new "Unread responses" tab lists cards with new replies or lines changed by someone else after you read them (19 tool tests pass). The tool code is still uncommitted in its review clone, so that run is blocked until it is committed. Cards for FlowCards' own window, moves into Least Concern and sort by priority are queued, not built. Nothing in the game changed. ([notes](work/notes/20261215-163514.md))
- Process tool only: FlowCards can open as its own app window (Edge app mode, no console, picks a free port, server stops when the window closes), with a desktop shortcut maker and `flowcards.bat` starting the same window (it flashes a console for a moment; the shortcut does not; 15 window checks pass). The tool code is uncommitted in its review clone, so the shortcut shows a message until it is copied to the FlowCards folder. Nothing in the game changed. ([notes](work/notes/20261215-182342.md))
- Process tool only: a Least Concern card sent to Refinement now ends with its new path, and the setup test passes on a copy of the main checkout's cards. The test passed on the worktree's cards even before the fix, because its first Least Concern card is refused by tracking.py and the refinement path never ran. Dragging a card in FlowCards itself has not been checked yet (play-test). Nothing in the game changed. ([notes](work/notes/20261215-184647.md))
- Process tool only: sending a card to Least Concern from FlowCards now moves the links other open cards have to it, so a send from backlog no longer fails on those dead links (it is still undone if check reports some other new problem). The setup tests pass in a copy of work/, but one fails on the main checkout (a send from Least Concern to refinement returns the wrong path), so card 06 stays open. The owner's own move has not been made yet. Nothing in the game changed. ([notes](work/notes/20261215-183414.md))
- Process tool only: FlowCards sorts each column by priority, using Doomerfall's 11 priority words, with cards that have no priority last (22 tool tests pass). The tool code is uncommitted in its review clone. Nothing in the game changed. ([notes](work/notes/20261215-183807.md))

## 2026-12-14

- A save whose Doom half no longer fits (its map changed since the save, or another Doom version or mod set) now loads from its Daggerfall half instead of being refused: you come back in the same place with your character, items, quests and records (kill and pickup records are kept, but on a changed map they may point at the wrong monsters and items), and a box says "Your save is out of date. Quests, items and stats should be intact, but world state may be lost or changed." Live monsters, the drawn gun and its loaded ammo, Doom-only pickups and your exact spot are lost; the save file is not changed. Checked by paired test runs (13 of 13 and 3 of 3 checks), not played by hand; a carried-over kill record was not tested. The bridge changed. ([notes](work/notes/20261214-214758.md))
- Process tool only: FlowCards, the card review board, now opens on this project's cards (`scripts/flowcards/flowcards.bat`), and moving a card there moves it through the tracking script. A card sent to Todo or Planning must already name its lane and model, or the move is refused. Undo after a send to Todo or Planning is not clean: the card is renamed and gets a "Sent back" line, which reads as a real send-back to the product owner and orchestrator ([oversight](work/oversights/20261214-flowcards-undo-reads-as-send-back.md)). FlowCards shows no answer boxes on these cards, because their questions are separate files, not a Questions: section. Checked by an end-to-end test on a copy of the cards (40 checks passed) that lists the six states (Backlog, Refinement, Planning, Todo, Done, Rejected) through FlowCards' HTTP API; the page itself was never opened in a browser, so its columns and send and drag controls are untested, and it was not run on the real cards; git now ignores FlowCards' working files. Nothing in the game changed. ([notes](work/notes/20261214-215642.md))
- Process tool only: the FlowCards tool itself was built, but sits in a review folder with no git history until it is copied to its own repository; a setup guide for it was written in the owner's wording. Nothing in the game changed. ([notes](work/notes/20261214-214800.md), [guide notes](work/notes/20261214-205304-flowcards-setup-guide.md))
- Process tool only: approved cards can now go to a planning stage first, where a worker writes a proposal and a card for the owner to approve, instead of building. Checked by the tracking script's tests, not by a real planning run; on a copy of the real work files two existing flow checks fail ("the first finish asks where the group starts", "the note taker ran once"), believed to be because the copy's merge records name commits missing from the test's throwaway repo (not verified). The overnight supervisor does not start planning lanes yet, and `AGENTS.md`'s repository map does not yet list `work/planning/`, `work/proposals/` or `work/planning-worker.md` (the worker could not edit it). Nothing in the game changed. ([notes](work/notes/20261214-205304-planningstage.md))
- Planning only: a proposal and two draft cards for FlowCards, a separate tool for reviewing cards, waiting on the owner's answers. Nothing in the game changed. ([notes](work/notes/20261214-205304.md))
- A quest target you hurt, then left and came back to, keeps its protection: the warring monsters ignore it (shielded 175 of 175 tics, 0 damage from monster hits; before, 0 of 175 and other monsters killed it, giving you the quest kill). The same change should also fix the New Game freeze and outdoor pack removal; neither was tested (the freeze was only seen to release). Checked in paired runs, not played by hand; the original crossfire test was not rerun to the end (busy machine). The engine and bridge changed, and in a Daggerfall session the bridge frame now takes one extra player snapshot per frame (a per-frame cost, noted for review). ([notes](work/notes/20261214-114038.md))
- An assembled gun now has the new gun's value, keeping its enchantments' share; its weight is set from the new gun's class too, but the test could not show a weight change (both guns weigh 1 kg under the Dwarven rule) (a Dwarven Pistol of Testing at 787 gold became a Silenced Pistol at 796), and it stays the same after a save and load. Enchanted guns and worn shop guns also keep their value through a load now, instead of dropping to the plain price (guns in older saves keep their saved value; an enchanted one that already lost its share stays at the plain price). A gun dropped on the floor and picked up still comes back at the plain price (filed). Paired test, not played by hand. ([notes](work/notes/20261214-115744.md), [first run](work/notes/20261214-111838.md))
- Gun pictures use far less memory: one Widowmaker SMG look went from about 560 MB (the report's measurement) to about 2 MB (the engine's own count of what it holds, a different measure), and pictures stay near their 256 MB limit while switching guns (peak 263.6 MB, the limit plus one look). The Widowmaker draws about 10 times faster; other guns are the same, except the Shredder Shotgun's first draw is about 7% slower. Its little screen is no longer coloured as muzzle flash, so in a metal it now takes the metal's tint. Measured in Doom alone with the DRLA set, flashes 0 pixels different. ([notes](work/notes/20261214-115605.md))
- Report only: gun drawing memory no longer grows without limit, but some is never freed; with every gun, metal and ammo seen it reaches about 1.9 GB (about 1.0 GB over start-up), measured in Doom alone. Graphics card memory and guns on the floor were not checked. Nothing changed; the never-freed parts are filed in `work/oversights/20261214-gun-memory-never-freed.md`. ([notes](work/notes/20261214-gun-leak-check.md))
- Gun drawing's saved data on disk now repairs itself: a damaged entry is noticed and redrawn, so a damaged entry no longer leaves a gun empty or wrong-coloured on a firing frame (a bug in the code that writes the data can still leave one frame empty for the session), and old or unused saved data is cleaned up. After updating, each gun's first equip is slow once. Checked in Doom alone with the DRLA set (all 97 flash guns 0 pixels different, 13 damage and build cases pass), not played by hand. ([notes](work/notes/20261214-131425.md))
- Gun drawing memory now stays under one limit and is freed: in the all-guns test it held at most 410 MB (limit 500) and process memory was flat in the final run (1686 MB at the third look, 1664 MB at the ninth; before, about 1.9 GB and still climbing); one earlier run rose 31 MB between looks 4 and 9, cause not found (filed); graphics card memory levels off but is still more than the count says (filed). Speed and pictures unchanged (0 pixels different). Checked in Doom alone and with Daggerfall connected (92 of 92 gun switches showed the right gun), not played by hand. ([notes](work/notes/20261214-134426.md))

- Check only: the game now starts and runs on OpenGL with DRLA loaded (also with the full Doomerfall mods in Privateer's Hold, and on OpenGL ES), even on the build that crashed on 2026-11-28; the old crash was most likely the graphics card running out of memory that day. Nothing in the game changed; a start-up checker was added, and nobody moved or fired on OpenGL. ([notes](work/notes/20261214-110911.md))
- Taking enchanted armor off by hotkey now stops its enchantment; before, every on and off added another copy of the power. Checked in a paired test with 8 presses (Running +15 when on, +0 when off), stock and DRLA, not played by hand. ([notes](work/notes/20261214-091343.md))
- Guards (palace guards, other passive guards and the city watch) are back after a save and load, the same ones in the same places with their health and weapons, still hunting you if they were; killed ones stay dead. Checked in a castle, a tavern and a street in paired runs; saves made before this change still lose their guards, and leaving and re-entering a castle after a load was not tested. The engine's save and the bridge changed. ([notes](work/notes/20261214-104318.md))
- Loading a dungeon's arrival autosave now gives the dungeon's ammo the same types (Regular, Silver, Adamantium and so on) as arriving fresh, instead of plain Doom ammo: all 37 pickups in Privateer's Hold matched. A Luck ammo drop waiting at the exact moment of a save is still lost (filed). Not played by hand. ([notes](work/notes/20261214-113148.md))
- The sinking floor tile (one in each of 69 dungeons) now sinks about 1,336 units over 9 seconds when stepped on and sets you down on the stairs below, and stays down. Whether it should sink at all is unproven: Daggerfall Unity never moved it, the original game has not been checked, and the owner has asked whether this is a fix or a new feature. How far and which way it goes are judgment calls. Shown in The Web of Trogdred by a test, not played by hand; the map converter changed. ([notes](work/notes/20261214-112016.md))
- Report only: every way the player launcher differs from plain UZDoom and Daggerfall Unity. The main finding: bloom, shadowmaps, SSAO, lens flare, screen wipe and background sound are forced back on at every start, and Doom keeps running when you alt-tab away. Three draft cards and three owner questions; nothing changed. ([notes](work/notes/20261214-114641.md))
- Test tool only: the city door check was wrong, not the doors: none of the 44 doors it called unreachable in map group 9183 (the City of Daggerfall, Ripwych Commons and the southern village) is, and four were entered in the game. The check now uses the game's own Use rule and a whole-map walk; it still wrongly flags Castle Daggerfall's front stair and the southern village (filed). Nothing a player sees changed. ([notes](work/notes/20261214-113042.md))

- Quest people waiting deep in a dungeon (for example Lord K'avar in Castle Wayrest) are now in Doom from the moment you enter, not only once you walk near them, and no longer vanish when you walk away. Checked in paired runs with K'avar, the Chrystyna Cultus scholar and the Tristore Laboratory barmaid; the scholar and barmaid come back after a save and load, and so does K'avar (checked later the same day on the joined build). Not played by hand. ([notes](work/notes/20261214-101153.md))
- The old placeholder monster packs (blocks of up to 12 Doom monsters every few countryside chunks) are gone; only Daggerfall's own outdoor packs appear. Loading an older countryside save removes the placeholder monsters and their corpses (36 in the save tried), and their dropped items stay. Measured in Doom alone with the pack chance forced to every chunk (192 monsters before, 0 after) and in a paired run (38 living placeholder monsters seen at the same point before the change, 2 after, both from Daggerfall's own pack), not played by hand. The engine changed. ([notes](work/notes/20261214-104311.md))
- Test tool only: the test bot now walks off ledges properly. Doom's map and the route data were right at the reported Wayrest and Woodborne Hall pits; the bot thought it had arrived while still on the ledge. Across 33 test dungeons, of 44,298 route drop links, 16,477 had the body still on the ledge at the drop's node before the fix, and 504 still do not fall even after the bot walks on and sideways (counted by a new converter report, not by play). Nothing a player sees changed. ([notes](work/notes/20261214-104327.md))
- Reinstalling the play folder no longer deletes Daggerfall's settings, key bindings and saves; after an interrupted install the next one puts them back (tested on a small stand-in folder). Checked with three installs on a copy of the play folder, using an older Daggerfall build, so a full game with a matching build was not started. ([notes](work/notes/20261214-104335.md))
- Check only: town monster packs at night do appear inside the town's own map: in Burgley a 4-monster pack came at 23:00, left at dawn, and the same pack was back the next night. Nothing changed. ([notes](work/notes/20261214-112139.md))
- Report only: why one gun's pictures use so much memory. The Widowmaker SMG holds about 560 MB per metal and ammo look, and every look used stays in memory; stored sensibly its pictures would be about 14 MB (the 560 also includes about 53 MB of shared drawing scratch). Its little animated screen is also treated as muzzle flash; in the Python reference pictures some ammo recolours it, not yet seen in the game. Owner's call, not decided: colouring the screen as a screen would change how it looks (see questions). Causes filed; nothing changed. ([notes](work/notes/20261214-gun-memory.md))

- Loading a save made near palace guards, Orsinium orcs, Scourg Barrow residents or the city watch no longer crashes Doom: all 9 main quest saves that crashed now load, and so does a plain save made inside Castle Daggerfall. Old saves still load. A save with city watch present was not tested, and passive guards (palace guards, Orsinium orcs, Scourg Barrow residents) do not come back after a load made inside a dungeon (filed); the city watch was not tested. The engine's save loading changed. ([notes](work/notes/20261214-savecrash.md))
- Doom's own Pistol, Chaingun, Shotgun and Super Shotgun (and the Chex guns) now use the loaded ammo's effects: Gemini Rounds fire two bullets, Small Gauge five, Black Powder hits for 340% at half speed, and the special shells and bullets pierce, burn, bleed and fragment as on DRLA guns. Before, they ignored the ammo and gave the old tier bonus. Without the mod they play exactly as stock Doom. Tested in Doom runs only, not with Daggerfall running or by ear. The DRLA Black Powder guns were not rerun after the change to the shared refund in `DoomerfallAmmoBullets.zs`. ([notes](work/notes/20261214-ammohook.md))
- Townspeople now live, work and stop only at buildings with a street door, and each person's places are all different: in the City of Daggerfall all 288 roamers have three places (before, all had two) and all 38 guards walk four stops (before, two). People no longer appear or vanish at door-less buildings, and Gothway Garden's 53 walks with no street path are gone. Measured in a paired run, not played by hand. ([notes](work/notes/20261214-093938.md))
- Check only: a killed outdoor pack member stayed dead after walking 2.08 km away into the countryside and back; 55 bodies were at the same spots (1 the pack's, 54 from old placeholder packs), after about 7 hours of game time, and none of the pack that was found came back to life. One of the test pack's two members was never found in Doom, and old placeholder monster packs still appear in the countryside (both filed). Nothing changed. ([notes](work/notes/20261214-093958.md))
- Review only: how gun drawing's saved precalculations stay correct. A changed mod or a new game version is redrawn correctly in every case tried (a change only to the PNG decoder or the non-PNG picture reader would not refresh the saved data), but a damaged cache entry can make one firing frame of a gun empty for good in the texture data, or give wrong colours there with no warning (not seen on screen); five smaller problems are listed for the owner. Nothing changed. ([notes](work/notes/20261214-093111.md))
- Report and test tools only: Doom's collision was compared with Daggerfall's models over castles, dungeon exteriors, towns, building interiors and dungeons. Every kind of place now gets the exact-shape map by default. The countryside keeps and building interiors match closely, but Castle Daggerfall's and Castle Wayrest's palace walls can be walked through at ground level, Castle Daggerfall's east and south wall walks have no top, and one L-shaped house model can be walked through in five of the six towns checked (Daggerfall, Ykalon, Midbrugh Hollow, Gothway Garden, Gothworth Commons). Nothing was played by hand. ([notes](work/notes/20261214-091338.md))
- Report and test tools only: dungeons have 873 invisible walls today across seven test dungeons (1,559 on 2026-12-04), and 423 of them are places where Doom's map is solid, or has too little room, where Daggerfall has open air; 290 are sorted into three converter causes, 87 are in a fourth whose cause is not yet traced, and 46 (headroom) are not sorted. A fix for one cause was tried (873 down to 839) but made Scourg Barrow worse, so it was kept out as a patch. Nothing a player sees changed. ([notes](work/notes/20261214-091333.md))
- Research only: a proposal to fix the Black Powder guns that pause oddly, by reworking our own pause code (about 60 lines), tried on a throwaway copy in the game on 24 DRLA guns; four questions for the owner. Nothing in the game changed. ([notes](work/notes/20261214-powder-fixes-proposal.md))
- The loaded ammo now changes a gun's muzzle flash in hand (for example Daedric's dark red against Regular's orange) on 97 DRLA bullet and shell guns, matching the reference pictures pixel for pixel in every ammo and material. Gun drawing moved into the engine and runs on many processor threads: with 14 threads, from the disk cache, the median gun is ready in 15 ms and an ammo change takes 6 ms, but the slowest (Widowmaker SMG) takes 89 ms and 40 ms; a first equip with nothing cached has a median of 44 ms, with 9 of 105 guns under 20 ms and the Widowmaker SMG at 380 ms. It stays on the processor; no graphics card version is needed (owner, 2026-12-14: "80ms is going to be good enough"). Changing ammo by reloading in a real Daggerfall session was not checked, and nothing was played by hand. ([notes](work/notes/20261213-222034.md), [speed-ups](work/notes/20261214-000934.md), [precalculation](work/notes/20261214-012916.md), [threads](work/notes/20261214-025804.md))

- The gun material test now matches the new log lines that name the ammo and skips guns whose hotkey was full (test tool only).

- Review only, with a new test tool: every bullet gun (8 in Doom, 79 in DRLA with every mod pack) was fired with Black Powder in the real game, and none crashed. Most guns pause correctly, but Doom's own Pistol and Chaingun ignore Black Powder entirely, the two kinds of Minigun behave in opposite ways, the dual Uzis stutter, a few guns fire faster than with Regular Bullets, quick taps are dropped, and one DRLA gun stops after one shot; suspected bugs and two questions were filed. ([notes](work/notes/20261214-034834.md))

- Ammo effects: Adamantium bullets and shells (+20%) and Ebony Black Powder pass through to a second enemy for full damage, Daedric shells and bullets (+50%) set every enemy they hit burning for the hit's damage again over 3 s, Orichalcum shells make enemies bleed for the hit's damage over 3 s, and Dwemer bullets (+35%) throw three fragments of a third of the hit behind the enemy. Projectile and rail guns get none of these and keep the old bonus, which the owner has not yet confirmed. Measured with both real games at the merge, not yet played by hand; every enemy bleeds for now, even ones without blood. ([notes](work/notes/20261214-034829.md))
- Every shell and bullet now has the owner's name (for example Gemini Rounds, Fine Buckshot, Ebony Sand) in Daggerfall's inventory, shops and info text and in Doom's pickup messages and HUD, and old Doom saves show the new names. The manual lists every ammo. Tested in Doom (stock and DRLA, and an old Doom save); the Daggerfall build compiles, but the inventory, shop and info popup were not seen in a real Daggerfall session. ([notes](work/notes/20261214-050610.md))
- New shells: Steel and Centurion slugs fire one or two tight slugs per barrel, Fine Buckshot fires twice the pellets, Adamantium fires fewer, heavier pellets, and Ebony Sand fires a wide cloud of grains that loses damage with distance (full up to 6 m, none by 36 m). The bonuses are Steel and Adamantium +20%, Moonstone +30%, Dwemer +35% and Ebony +300% up close; measured with real Daggerfall, except Moonstone shells came out at +20% (suspected bug filed). The Jackhammer, projectile shotguns and rail guns fire as before and keep the old tier bonus. Not yet played by hand. ([notes](work/notes/20261214-002943-ammotypes.md))
- New bullets: Moonstone (Gemini Rounds) fires two bullets at 70% each, Orichalcum (Small Gauge) a small spray of 5 pellets at 37% each, and Ebony Black Powder hits for 3.4 times but makes the gun fire at half speed. Projectile and rail guns get the tier's old bonus instead. Measured with real Daggerfall, not yet played by hand; burst guns with Black Powder are untested. ([notes](work/notes/20261214-002943-ammobullets.md))
- Each ammo now changes how a gun's shot sounds: quieter for Moonstone and Mithril, about the same volume as Regular for the rest, though the bass- or treble-boosted ones come out about 2 dB quieter (the louder levels the owner set are held at 100%), higher or lower, and with more or less bass or treble; reloads are unchanged. Bass and treble boosts are held to about 2 dB, a judgment call not yet measured on real sounds, so heavy ammo should not be clearly quieter; the owner is asked whether more boost is wanted. Checked on live sound channels by a test, not yet heard by the owner. The engine's sound code changed. ([notes](work/notes/20261214-002943-ammosounds.md))
- Test tool only: the test bot can now read and answer Daggerfall windows (take a guild quest, read the journal, use and drop items, answer a riddle, fast travel, rest), walk a whole dungeon through its doors, cast Levitate to reach ledges, walk from a setup start in front of a town building door into the building to a person (a start from the town gate is not done), and kill monsters in its way; a quest enemy killed that way moves the main quest on. It still cannot walk all the way to a main quest target in Wayrest, where the map and its walk data disagree, or in Woodborne Hall, where the bot stops at a wall its walk data calls open (cause not checked). Nothing changes in a normal game. ([notes](work/notes/20261213-233521-questbot.md), [walking](work/notes/20261213-233521-questbotb.md), [second run](work/notes/20261214-001043.md), [third run](work/notes/20261214-010210.md))
- Test tool only: one command now makes a save at the start of each main quest dungeon (18 of 19), and a Haiku-played bot tried them one at a time: it finished Shedungent (talk to Nulfaga) and Castle Llugwych (take the reward) in under a minute each; 9 of the 18 saves crash Doom when loaded (the notes think players may hit this too; not checked in a normal game); of the other 9, six stuck on walk data dead ends or bot gaps, and Tristore Laboratory was not played (budget). The bot can now see Daggerfall's loot piles. Nothing else changes in a normal game. ([notes](work/notes/20261214-034839.md))
- Test tool only: the two finished main quest dungeons now replay with no model, unseen, at 4x Doom speed, in about 1 minute for both plus one broken on purpose that fails as it should; new finishes are recorded for replay automatically. ([notes](work/notes/20261214-052813.md))

- Letting go of the trigger for even one tic (1/35 s) now restarts the Automatics burst bonus, in place of the old 0.3 second gap; holding the trigger never restarts it, however slow the gun. Passes its tests in Doom runs and with a real Daggerfall session, not yet played by hand. ([notes](work/notes/20261213-221701-burstreset.md))
- A shot, its explosion, fragments and what they spawn now carry the gun that fired them, with no guessing by distance (blood and things spawned during a hit's damage are never tagged; a barrel's napalm aimed at the player is now untagged, so its hits earn no gun perks). In the standalone test they also carry the gun's material and the loaded ammo's type and material; in Doomerfall runs those two values have only shown as None so far. Gun perks and skill training should work as before, but the Daggerfall-paired, Rifles, Shotguns, Energy and Pistols tests were not run. The engine now records which thing spawned which on every map, with no change to play in plain Doom. ([notes](work/notes/20261213-221701-projectiletag.md))
- Groundwork for the new ammo types: each ammo type can now have its own material bonus, and loaded ammo can change the pellets, damage and spread of bullet shots (projectile shots only get angle and pitch, and rail guns have no hook yet). Nothing a player sees changed yet: no ammo uses it and every bonus is as before. Includes a test ammo behind a flag and a list of DRLA's 32 shell and 72 bullet guns. ([notes](work/notes/20261213-221701-ammotypes.md))
- A rocket or other shot now keeps the damage bonus of the gun and ammo that fired it, so switching guns while it flies no longer changes its damage: an Ebony rocket fired at +50% still hits for 30 after a switch to a pistol, the same as with no switch. Its explosion and fragments keep it too. Passes its new test and the damage bonus test in Doom runs with a stand-in for Daggerfall, not yet tried with a real Daggerfall session or played by hand. The DRLA version of the damage bonus test fails 2 of its 9 checks, the same as before this change. ([notes](work/notes/20261214-002943.md))
- Research and tool prototypes only: gun flash layer tools and muzzle heat and smoke prototypes, from the gun-colour branch. ([notes](work/notes/20261208-muzzle-offgassing-research.md))
- Owner rulings: gun sounds never go over 100% volume, and Moonstone ammo names. Designer verdict, not the owner's: how barrels count on guns held two at a time ([gamedesign/decisions](gamedesign/decisions.md)). The ammo proposal was updated ([proposal](work/notes/20261213-ammo-types-proposal.md)).

## 2026-12-13

- The owner's default key layout is set on a fresh install: WASD, G cast, V change ammo, T fast travel, H transport, Z rest, C character, B spellbook, M map, and the rest of the owner's table. Keys you already changed are kept, and plain Doom keeps its normal keys. DRLA loses its default V, B, C and M binds. Every Daggerfall window key was pressed in a paired run and opened its window, except the spellbook: that test character carries none. ([notes](work/notes/20261213-162759.md))
- F kicks with any weapon out, with the fist's damage, reach, boots and fatigue, and you can keep firing and reloading while you kick. The leg is drawn behind the gun where the fist's kick appears, and the kick counts as Hand-to-Hand with none of the gun's bonuses. ([notes](work/notes/20261213-192623.md))
- Pausing Doom (Escape menu, console or Pause key) now pauses Daggerfall too, so poison, disease and the clock stop. The window going to the background also pauses both by default, but play.bat turns that off (i_pauseinbackground 0). Daggerfall also carries on after Doom's death menu and after its title screen. Fast travel to a town not yet converted shows "Loading..." at once and no game time passes while it loads (about 49 s in the latest slowed test, 47 s in the first). The bridge changed. ([notes](work/notes/20261213-162759-pausesync.md), [continued](work/notes/20261213-192623-pausesync.md))
- Doom's close key no longer skips a Daggerfall question that needs an answer: quest Yes/No and multiple-choice boxes, the court's questions and sentence. The Create Item list is changed too, but no test has run it yet. Ordinary windows still close. ([notes](work/notes/20261213-192623-answerwindows.md))
- Tracking work: the work lists became one file per item, written by a script, and the card queue is kept in git. Owner-approved flash cards 1 to 4 (held for the F14 merge) and draft ammo-type cards (in refinement, not approved) were added, not yet built. ([notes](work/notes/20261213-ammo-and-flash-handover.md))
- Owner rulings: Daedric ammo burns like Energy Weapons, with no fire trail for now, and 20 ms covers redrawing a whole gun ([gamedesign/decisions](gamedesign/decisions.md)). Adherence to your role and its process is not optional ([AGENTS.md](AGENTS.md)).

- The play folder has Gun Test saves (every gun in every material, at five skill levels) and a Magic Test save. The tools that make them now cope with Schism's lower-case "game saved". ([how to remake them](tools/test_saves/README.md))
- Townspeople spend the day all over town, houses included, instead of crowding shops and taverns. They stand in pairs and small circles facing each other, or alone. In a simulated City of Daggerfall, shops draw 2.7 times a house's crowd for their size (was 11) and taverns 4.5 times (was 9). The bridge changed, so both games must be rebuilt. ([notes](work/notes/20261212-231805.md))
- Assembling a gun with mod packs keeps its Daggerfall material, and Daggerfall now knows about the new gun. Its other properties carry over too, which the owner has not decided. The bridge changed. ([notes](work/notes/20261212-233537-bugfixb.md))
- Names under the crosshair show from 125 units instead of 96 for items, containers, doors and monsters (dungeon doors: was 64). Use still reaches as far as before. ([notes](work/notes/20261213-000240.md))

## 2026-12-12

- Lockpicking: the click on hitting a target is now loud enough to hear over the music, and a target swells, wiggles and flashes as it turns green. ([notes](work/notes/20261212-234139.md))
- Guns lying in dungeons already get a Daggerfall material; a new test (`tools/placed_gun_material`) confirms it stays the same in every new game and through saving, loading and picking up. ([notes](work/notes/20261212-233537.md))
- **Lockpicking sounds** (`lockpick` 08, 09): a click when the pick hits a white target, Daggerfall's unlock sound when the lock opens, and the owner's zip tie sound on every miss or broken pick. Daggerfall's clips are read from the player's own data. Notes: `work/notes/20261212-231809.md`, `work/notes/20261212-233255.md`.
- Shops show the real names of guns of Silver or better again, such as Mithril Chaingun, and their Info text has its weapon types back. ([notes](work/notes/20261212-191828.md))
- Everything merged since the last play build, up to the corpse change, was built and tested together. ([notes](work/notes/20261212-batch41-merge.md))
- Weekly main quest test: all 35 stages start, Doom enters their 20 dungeons, and a test trigger for each stage's steps found no blockers. Walking the route, Use and pickups are not part of it, and five stages with several endings are covered to their first ending. ([notes](work/notes/20261212-171357.md))
- Every corpse now decays after 3 game days, machines and skeletons included. The items they dropped stay and the monsters stay dead. ([notes](work/notes/20261212-163238.md))
- City guards called at the same place and game time carry the same weapons in every game, and a new guard is never mistaken for one whose body is in the save. How many guards come is still random. ([notes](work/notes/20261212-161210.md))
- Daggerfall searches a dungeon for loot only when new loot appears, not about eight times a second. In Castle Daggerfall that saves about 3 to 15 ms of work a second. ([notes](work/notes/20261212-152031.md))
- Monsters placed in dungeons look toward the nearest door they have a clear line to, about 57% of them in four dungeons; the rest keep their random direction. Open archways do not count as doors. ([notes](work/notes/20261212-152145.md))
- More of the world is the same at the same place and time: where quest items are hidden, who has work, houses for sale, bookshelves, region events and prices, and a coven's daedra of the day. Weather is not included yet. ([notes](work/notes/20261212-150803.md))
- The BFG 9000 is uncommon in shops, quest rewards and dungeon loot. A Dai-Katana quest reward can become any gun of its tier instead of always a BFG. Dungeon maps converted before this must be made again (a play install does that). ([notes](work/notes/20261212-150241.md))
- The same enemy or house container at the same place and time now holds the same loot, including random encounters, guards and summoned enemies. ([notes](work/notes/20261212-142322.md))
- Soul Trap works on Doom monsters: one that dies while trapped fills an empty soul gem with its own soul, which the item maker accepts. A worn, empty Azura's Star fills from any kill you make. The bridge changed, so both games must be rebuilt together. ([notes](work/notes/20261212-141557.md), [star fix](work/notes/20261212-144801.md))
- The leftover fraction of a magicka point is saved with your character, so saving and loading no longer changes what you can spend. ([notes](work/notes/20261212-142617.md))
- Report only, no game change: the autosave made on entering a dungeon is written before its ammo gets tiers, so loading it leaves that ammo Regular. Fix options wait on the owner. ([report](work/notes/20261212-144646.md))
- Quests that pick a random dungeon skip the 28 graveyards with no entrance. Stock quests could not pick them before either, so this only guards added quests. ([notes](work/notes/20261212-132718.md))
- If a quest teleport fails before you leave, the game now says "Teleport failed. This shouldn't happen, please report a bug." and where to find the log file to upload. ([notes](work/notes/20261212-135505.md))
- Proposal only, no game change: which Schism or Walpurgis effect each Daggerfall damage spell uses, with damage numbers next to the guns. Waits on the owner. ([proposal](work/notes/20261212-damage-spells-mapping-proposal.md))
- The New Game summary sheet no longer shows Daggerfall's reflex list; plain stone fills the space. ([notes](work/notes/20261212-133336.md))
- The list behind the look label can no longer point at something that was removed after changing maps, which could have crashed Doom; the list is dropped on every map change. ([notes](work/notes/20261212-134302.md))
- Test tools: games left running after a test's time limit could not be reproduced and the cause is unknown; `quiet_run.py` now names and ends any of its own programs that survive. ([notes](work/notes/20261212-134848.md))
- Use works on witches at covens: outdoor people and objects hidden for being far away come back after you walk into the next map area, where they used to stay hidden for good. ([notes](work/notes/20261212-124212-oversightfix.md))
- Lockpicking minigame: 1 to 5 marks by how hard the lock is, placed with Use or Fire; Lockpicking gives up to 4 retries before a pick breaks; nothing else works until it ends, Escape quits, and being hurt no longer stops it. Sounds wait on the owner's choice. ([notes](work/notes/20261212-130305.md), [sound candidates](work/notes/20261212-133750.md))
- Fast travel to a town Doom takes over 30 seconds to build no longer pulls you back to where you left: Daggerfall waits for as long as Doom is still working. ([notes](work/notes/20261212-130927.md))
- Research only, no game change: proposed enemy themes for the main quest dungeons ([notes](work/notes/20261212-131340.md)) and which main quest places get new enemies on a story return ([notes](work/notes/20261212-132012.md)). Both wait on the owner.
- Test saves for people: `tools/test_saves/` makes 55 Gun Test saves (every gun in every material, five skill levels) and one Magic Test save (144 spells, spellmaker access, 8 awake monsters). Not yet in the play folder, which needs a newer build first. ([gun notes](work/notes/20261212-105217.md), [magic notes](work/notes/20261212-124604.md))
- Daggerfall's data no longer goes through Doom's network stream, so moving many guns or looting many piles in one visit can't crash with "Attempted to write past end of stream"; the build fails if new code sends it there again. ([notes](work/notes/20261212-124212.md))
- Quests repeat: the same giver at the same place and game minute offers the same quest, with the same people, foes, names and foe spawn rolls, also after a save and load. ([notes](work/notes/20261212-121915.md))
- The player install no longer forces Doom into a window: it starts fullscreen or windowed as last set in Options. Not yet tried in a real install. ([notes](work/notes/20261212-124034.md))
- Supply crate piles are gone from dungeons; all other dungeon loot stays where it was. A save made inside a dungeon no longer loads if that dungeon's map is rebuilt. ([notes](work/notes/20261212-122335.md))
- All ammo prices tripled in every tier (Regular: 9 gold a bullet, 27 a shell, 90 a rocket or cell); ammo in old saves and shop stock is repriced on load. ([notes](work/notes/20261212-122823.md))
- Shop ammo comes as shop lots: weapon smiths and armourers carry lots of one rare material and often a big specialty (300 to 2000), general stores about 200 of each basic kind, other shops a few odd stacks. Total shop ammo is 12% lower than before; how to raise it is open. ([notes](work/notes/20261212-111857.md))
- Civil War armies are normal enemies: either side attacks you on sight or sound, and they still fight each other. The stances that ignored you are gone. ([notes](work/notes/20261212-120803.md))
- Touch spells land on the monster in punch reach, or at punch reach in front of you. ([notes](work/notes/20261212-105207.md))
- Crowd spells (Paralyze, Silence, Pacify, Charm) reach only what Doom's splash would, so walls and closed doors stop them. ([notes](work/notes/20261212-115319.md))
- Every Daggerfall weapon or shield in loot, shops, rewards and starting gear is now a Doom gun of the same material, with its enchantments and name; arrows become bullets. Artifact powers do not work on the guns yet. ([notes](work/notes/20261212-105532.md))
- Lane saves no longer commit logs or build output (they are moved to the run's `left-out` folder) and stop if a file holds a machine or license identifier. ([notes](work/notes/20261212-105312.md))
- Loading a save drops a quest teleport or Recall under way, weapon heat and unreported XP from the game being left; Daggerfall stays paused for as long as Doom is loading. ([notes](work/notes/20261212-092935.md))
- Quest targets stay out of other monsters' fights: neither side can hurt or target the other, and they join no Civil War army. ([notes](work/notes/20261212-101516.md))
- Removed the unused code for the old random outdoor packs; play is unchanged. ([notes](work/notes/20261212-100715.md))
- Closed shops and locked houses stay shut, by Daggerfall's hours and lock rules. Lockpicks (the dungeon minigame) and the Open spell are the ways in. ([notes](work/notes/20261212-093945.md))
- Lane builds no longer open the "Starting IPC server" window on the owner's screen. ([notes](work/notes/20261212-ipc-popup.md))
- Monster-drop piles and player-dropped piles far from the entrance survive leaving and loading, and all of a dungeon's own treasure piles are listed on arrival. ([notes](work/notes/20261212-084900.md))
- Shops stock Doom guns after loading a save in a fresh session. ([notes](work/notes/20261212-084905.md))
- Loading closes any open Daggerfall window and drops a pending level-up from the game being left. Doom's close key keeps the level-up sheet open until its points are spent. ([notes](work/notes/20261212-084855.md))

## 2026-12-06 to 2026-12-09

Merged after the play build (38505dad); written up late, on 2026-12-12.

- Guns of Silver to Daedric are drawn in their material's colour on the floor, in hand and in the inventory. ([notes](work/notes/20261206-200610.md))
- Weapon heat prototype: guns heat up and shimmer as they fire. Still being tuned. ([notes](work/notes/20261209-223238.md))
- Invisible and nearly invisible enemies no longer spawn; the Spectre's shimmer stays. ([notes](work/notes/20261209-223300.md))
- A quest foe leads its own pack, and leaders inside houses are smaller than an Arachnotron. ([notes](work/notes/20261209-174109.md))
- You can fall twice as far before it hurts. ([notes](work/notes/20261208-224006.md))
- Footsteps follow the ground: soft on grass, loud on stone and wood. ([notes](work/notes/20261206-191338.md))
- Attributes have new descriptions, and each point of Strength carries 2 kg. ([notes](work/notes/20261206-204036.md))
- The Skills menu looks like a Daggerfall screen. ([notes](work/notes/20261206-212133.md))
- Fewer stray engine messages reach the player's screen. ([notes](work/notes/20261206-202306.md))
- Energy Weapons counts for the starting gun. ([notes](work/notes/20261209-174119.md))
- Entering a place no longer resends every recorded death. ([notes](work/notes/20261208-221208-bugfixb.md))
- Left-clicking a lockpick no longer says it is broken. ([notes](work/notes/20261208-225418.md))

## 2026-12-04

Batch 35 (verify/batch35).

- Quest travel and teleports run on the integration branch, quest foes can be calmed (and are immune until punched), and Doomguy gets an Endurance bonus of 11 with a 0.77 advancement rate. ([travel](work/notes/20261204-220300.md), [calmed foes](work/notes/20261204-222548.md), [Doomguy](work/notes/20261204-194246.md))

Batch 34 (verify/batch34).

- Townspeople appear and disappear at real doors, with no jumps across a street. ([notes](work/notes/20261204-053643-townspeople.md))

Batch 33 (verify/batch33).

- Exact-shape exteriors (towns, dungeon exteriors, wilderness places) are available in the game behind `DD_EXACT_SHAPE=1`. ([notes](work/notes/20261204-053642-mapshape.md))

Batch 32 (verify/batch32).

- From Jumping 75 the player takes no falling damage. ([notes](work/notes/20261204-053642.md))
- Energy Weapons 50, 75 and 100 add explosions to the burn. ([notes](work/notes/20261204-060240.md))
- Doomguy gets 25 hit points per level. ([notes](work/notes/20261204-053643.md))

Batch 31 (verify/batch31).

- Daggerfall windows that Doom silently ignored now open. ([notes](work/notes/20261204-033752.md))
- Monsters in Privateer's Hold now notice the player. ([notes](work/notes/20261204-044238.md))
- Quest-foe town test runs no longer hold Doom's flow (test tools only). ([notes](work/notes/20261204-050510.md))

Batch 30 (verify/batch30).

- Damage from energy splash and Automatics penetration gets Daggerfall's damage bonus only once. ([notes](work/notes/20261204-015243.md))
- A failed quest teleport to a place off the travel map is retried. ([notes](work/notes/20261204-021647.md))
- Checked that the ammo tier on a map change is not a bug (test only). ([notes](work/notes/20261204-032859.md))
- The QA bot gets fight commands and a sweep that fires every gun (test tools only). ([notes](work/notes/20261204-020211.md))

Batch 29 (verify/batch29).

- Fewer invisible walls in exact-shape dungeons. ([notes](work/notes/20261203-231224.md))
- Exact shape is now the default dungeon converter. ([notes](work/notes/20261204-010258.md))

Batch 28 (verify/batch28).

- Dropped enchanted guns keep their enchantment pools and ammo tier. ([notes](work/notes/20261203-203417.md))
- Quests that need a typed dungeon parse again. ([notes](work/notes/20261203-205258.md))
- A stuck quest teleport gives up in about 3 seconds. ([notes](work/notes/20261203-231855.md))
- A monster whose corpse is gone stays gone. ([notes](work/notes/20261204-004705.md))
- The item maker no longer offers gun enchantments that do nothing. ([notes](work/notes/20261203-223505.md))
- The carried light burns outdoors at night. ([notes](work/notes/20261204-011731.md))

## 2026-12-03

Batch 27 (verify/batch27).

- The converter builds exact-shape towns, building interiors, dungeon exteriors and wilderness. ([notes](work/notes/20261203-221241.md))
- The Schism and Walpurgis mods load beside DRLA. ([notes](work/notes/20261203-203416.md))
- The load freeze was rechecked on fresh saves (test tools only). ([notes](work/notes/20261203-193341.md))
- The wrong-dungeon report was rechecked and found stale (test tools only). ([notes](work/notes/20261203-192039.md))

Batch 26 (verify/batch26).

- The converter can build dungeon collision from Daggerfall's model faces, off by default. ([notes](work/notes/20261202-221452.md))

Batch 25 (verify/batch25).

- Screenshot checks reject blank or wrong-size frames, and paired perk tests cannot die (test tools only). ([notes](work/notes/20261202-215414.md))
- Shotguns 25 tightens the spread instead of speeding the reload. ([notes](work/notes/20261202-220831.md))
- The first town after launch loads in Daggerfall's season. ([notes](work/notes/20261202-221452.md))
- Hauling replaces Centaurian, and Doomguy is a preset class. ([notes](work/notes/20261202-223225.md))
- Spells can be recast with X, and self spells work through Doom. ([notes](work/notes/20261203-153059.md))
- Dungeon actions can set quest flags, show text and ask riddles. ([notes](work/notes/20261203-135152.md))
- The player no longer starts inside solid geometry. ([notes](work/notes/20261203-135151.md))

## 2026-12-02

Batch 24 (verify/batch24).

- Building interiors are as dangerous and as rich as the building, and leather and chain armor split Iron's share. ([notes](work/notes/20261128-113244.md))

Batch 23 (verify/batch23).

- A down face just above a floor no longer turns the room above solid. ([notes](work/notes/20261201-232214.md))
- Rain and cricket loops stop indoors and stay out of saves. ([notes](work/notes/20261201-232108.md))
- The HUD shows a hotkey row. ([notes](work/notes/20261201-235533.md))
- Enchanted guns keep their powers through a floor drop. ([notes](work/notes/20261201-232133.md))
- Attribute help now matches the rules. ([notes](work/notes/20261202-014006.md))
- Quest foes stay whole near a dungeon entrance. ([notes](work/notes/20261202-011150.md))
- Quest calm and teleport messages show once, and an outdoor quest item drops once. ([notes](work/notes/20261202-010431.md))
- Monster prices were measured, and projectile damage is floored at 10% of sheet damage. ([notes](work/notes/20261202-010431-monsterdps.md))
- Outdoor crimes bring guard bots. ([notes](work/notes/20261201-161357.md))
- Wide-cone guns splash 10% energy damage instead of 20%. ([notes](work/notes/20261202-013802.md))

## 2026-12-01

- Skills rise the moment they are earned. ([notes](work/notes/20261201-165051.md))
- Perk popups and the skill-point fanfare now work in real play. ([notes](work/notes/20261201-161356.md))

Batch 21 (verify/batch21).

- Foliage keeps the distant view when leaving a town or dungeon exterior. ([notes](work/notes/20261201-161356-foliagepop.md))
- Quest foes and quest stand-ins appear as Doom packs. ([notes](work/notes/20261201-161356-questsbasic.md))
- Quest items show in Doom and can be taken. ([notes](work/notes/20261128-200750.md))
- Out-of-date character sheets are converted on load. ([notes](work/notes/20261201-172206.md))

Batch 22 (verify/batch22).

- Added a sweep of stuck quests and a fix for outdoor ambush quest items. ([notes](work/notes/20261201-184222.md))
- Climbing speed follows Speed. ([notes](work/notes/20261201-180625.md))
- The item maker can enchant guns with Daggerfall enchantments. ([notes](work/notes/20261201-172523.md))
- Intelligence and Personality scale gun enchantment damage. ([notes](work/notes/20261201-190857.md))
- Researched whether enchanted guns can be told apart (they cannot yet). ([notes](work/notes/20261201-190314.md))
- Damage bonuses now stack as designed. ([notes](work/notes/20261201-181452.md))
- Dungeon entrances are safer, with at most a small group nearby. ([notes](work/notes/20261201-183353.md))
- Dungeon rooms and hallways roll DRLA X loot. ([notes](work/notes/20261201-190314-maploot.md))
- Towns at night and the wilderness get seeded outdoor monster packs. ([notes](work/notes/20261201-183418.md))
- Corpses are kept in Privateer's Hold with DRLA (test tool and notes only). ([notes](work/notes/20261201-181407.md))

## 2026-11-28

- Distant ground follows the season. ([notes](work/notes/20261128-170008.md))
- A load during startup no longer freezes both games. ([notes](work/notes/20261128-163752.md))
- Both games now enter the same dungeon. ([notes](work/notes/20261128-163721.md))
- Weapon mod packs apply in one use. ([notes](work/notes/20261128-184418.md))
- Dungeon water over ramps is drawn. ([notes](work/notes/20261128-185142.md))
- Technical messages no longer show on the player's screen or console. ([notes](work/notes/20261128-174450.md))
- Shotguns 75 and 100 give extra knockback. ([notes](work/notes/20261128-155433.md))
- Passive guards behave as in Daggerfall. ([notes](work/notes/20261128-143559-passiveguards.md))
- DRLA punch and kick use Daggerfall fatigue. ([notes](work/notes/20261128-151309.md))
- Find NPC is now a normal control on the N key. ([notes](work/notes/20261128-145721.md))
- Wrote a proposal for a shared map generator (notes only). ([notes](work/notes/20261128-122232.md))
- Doomerfall has its own HUD on Daggerfall maps. ([notes](work/notes/20261128-143559.md))
- Rifles give Rifles experience, with damage scaling and four perks. ([notes](work/notes/20261128-153147.md))
- Open doors that still blocked the way no longer do. ([notes](work/notes/20261128-153147.md))
- Several fixes make levels load faster. ([notes](work/notes/20261128-142849.md))
- The creation attribute bonus panel is hidden until the attribute help is correct. ([notes](work/notes/20261128-142850.md))

Batch 18 (verify/batch18).

- "Unknown net command" no longer appears after a long frozen save. ([notes](work/notes/20261128-061011.md))
- DRLA weapon mod packs are Daggerfall items sold in shops and dropped in dungeons. ([notes](work/notes/20261128-081059.md))
- Automatics slow-band bullet hits show a small explosion. ([notes](work/notes/20261128-085803.md))
- DRLA X gizmo kits are placed in dungeons and treasure piles. ([notes](work/notes/20261128-080138.md))
- Checked interior doors and found none are exported (notes only). ([notes](work/notes/20261128-064918.md))
- Regular ammo prices are back to 3 times the base price. ([notes](work/notes/20261128-065910.md))
- Luck drops follow the pickup mix, and guard kills roll too. ([notes](work/notes/20261128-064906.md))
- Civil War-safe rooms outside Civil War dungeons become their own small war. ([notes](work/notes/20261128-073309.md))
- Resting in a dungeon can bring a Doom monster pack ambush. ([notes](work/notes/20261128-072945.md))
- Profiled load times (report only). ([notes](work/notes/20261128-092351.md))

Batch 17 (verify/batch17).

- Skill XP now reaches Daggerfall in real play. ([notes](work/notes/20261128-054705.md))
- Doom poison goes through Daggerfall. ([notes](work/notes/20261128-052742.md))
- Researched DRLA gun skills (notes only). ([notes](work/notes/20261128-060249.md))
- Proposed how townspeople could walk through doors (notes only). ([notes](work/notes/20261128-054504.md))

Batch 16 (verify/batch16).

- The QA bot can fly. ([notes](work/notes/20261128-043907-qafly.md))
- Added a monster hitbox check (test only). ([notes](work/notes/20261128-050238.md))
- Quest gold follows the area level. ([notes](work/notes/20261128-045547.md))

Earlier on `integration`.

- Starting guns are always Iron, and Doom weapon names follow their material. ([notes](work/notes/20261128-041300.md))
- Jumping follow-ups: short falls are free, and every jump counts as a Jumping use. ([notes](work/notes/20261128-040751.md))
- Lockpicks are sold in shops and dropped in loot. ([notes](work/notes/20261128-043907.md))
- Rest works once nearby monsters are dead. ([notes](work/notes/20261128-025401.md))
- A town map's forest follows Daggerfall's season. ([notes](work/notes/20261128-030227.md))
- Explosives is governed by Strength and Energy Weapons by Agility. ([notes](work/notes/20261128-033943.md))
- Set the owner's perk numbers for Explosives. ([notes](work/notes/20261128-035234.md))
- Added a metric that scores how well converted collision matches Daggerfall. ([notes](work/notes/20261128-002113.md))
- Exterior collision is capped at the models, so nothing above a model is an invisible wall. ([notes](work/notes/20261128-000336.md))
- Exteriors are scored by the same collision metric as dungeons. ([notes](work/notes/20261128-011359.md))
- Automatics perks at 25, 50, 75 and 100. ([notes](work/notes/20261127-231039.md))
- The item maker offers gun skills. ([notes](work/notes/20261128-005209.md))
- Dungeons are as dark as in Daggerfall Unity, and outdoor sprites take the ground's daylight. ([notes](work/notes/20261128-021156.md))
- Health pickups lean per dungeon like the ammo kinds. ([notes](work/notes/20261128-014051.md))
- The location record's DDLOC lines no longer cover the screen. ([notes](work/notes/20261127-234114.md))
- Each shot credits the exact gun that fired it. ([notes](work/notes/20261127-212559.md))
- Pistols perks: faster fire-rate damage, quicker reloads, overkill, Deadeye and shrapnel. ([notes](work/notes/20261127-115755.md))
- Find an NPC in dev mode with a gold chevron pointing to them. ([notes](work/notes/20261127-211845.md))
- Quest-placed NPCs appear in Doom and can be talked to. ([notes](work/notes/20261127-233201.md))
- Townspeople killed in Doom leave no corpse, while guards and Daggerfall creatures keep theirs. ([notes](work/notes/20261127-084126.md))

## 2026-11-27

- Doom applies every attribute, Jumping and gun skill rule in one place. ([notes](work/notes/20261127-212311.md))
- Attribute rework for Strength, Agility and Luck. ([notes](work/notes/20261127-185409.md))
- Backstabbing does up to 5 times damage to enemies that have not noticed the player. ([notes](work/notes/20261127-183500.md))
- The player can swim in Daggerfall's outdoor water. ([notes](work/notes/20261127-183525.md))
- Gun values are a fifth of what they were. ([notes](work/notes/20261127-215001.md))
- Travel can be chosen from the logbook. ([notes](work/notes/20261127-212311-sheettravel.md))
- Each shop has its own breadth, favoured kinds and delivery rhythm. ([notes](work/notes/20261127-135114.md))
- The HUD ammo symbol shows the loaded ammo tier's icon. ([notes](work/notes/20261127-175653.md))
- Dungeon collision is smoother, with walkable ramps and flat ceilings. ([notes](work/notes/20261127-035402.md))
- The bridge drift check reads the protocol version from the header. ([notes](work/notes/20261127-183030.md))
- The paired New Game driver no longer stalls at message boxes. ([notes](work/notes/20261127-183307.md))
- Interaction skills train through crouching Use and Daggerfall's own windows. ([notes](work/notes/20261127-171339.md))
- Running trains the Running skill. ([notes](work/notes/20261127-175327.md))
- Shop shelves sell off and restock over time like a ledger. ([notes](work/notes/20261127-125844.md))
- Shop deliveries arrive as story lots, and Doom guns are for sale by tier. ([notes](work/notes/20261127-143351.md))
- Added the Skills menu and Skill XP. ([notes](work/notes/20261127-140808.md))
- Every skill rise plays Daggerfall's skill point sound. ([notes](work/notes/20261127-162114.md))
- Tab opens a menu with the character sheet, spellbook, inventory and map. ([notes](work/notes/20261127-170741.md))
- Added a burn system that pays out damage over 3 seconds. ([notes](work/notes/20261127-132535.md))
- Energy Weapons perks add burn. ([notes](work/notes/20261127-143552.md))
- Left-clicking an attribute shows Daggerfall's text and Doomerfall's rule. ([notes](work/notes/20261127-134458.md))
- Luck gives a chance that a kill drops ammo. ([notes](work/notes/20261127-112323.md))
- Menu popups use Daggerfall's font. ([notes](work/notes/20261127-121932.md))
- The town's danger level applies on the town's own map. ([notes](work/notes/20261127-110527.md))
- Town bulletin boards can be read. ([notes](work/notes/20261127-130322.md))
- Explosives perks. ([notes](work/notes/20261127-101856.md))
- Shotguns perks. ([notes](work/notes/20261127-110332.md))
- Energy Weapons perks before burn. ([notes](work/notes/20261127-124542.md))
- Added a dev flag that marks about half of all dungeons as discovered. ([notes](work/notes/20261127-133500-devtravel.md))
- Every shop gets a fixed level from its quality and town class. ([notes](work/notes/20261127-100827.md))
- Shop shelves restock at the shop's own level. ([notes](work/notes/20261127-103953.md))
- Houses and guild halls use their own quality for loot and stock. ([notes](work/notes/20261127-120125.md))
- T opens Daggerfall's transport menu. ([notes](work/notes/20261127-113137.md))
- Y shows Daggerfall's status boxes in Doom. ([notes](work/notes/20261127-103722.md))
- Every Doom weapon has a gold value and weight and can be sold in shops. ([notes](work/notes/20261127-095003.md))
- Entering a shop or open home shows Daggerfall's greeting. ([notes](work/notes/20261127-110956.md))
- Use on a townsperson opens Daggerfall's talk window. ([notes](work/notes/20261127-084059.md))
- Every shot, and what it sets off, carries the gun that fired it. ([notes](work/notes/20261127-080929.md))
- Looking at a pickup shows its name. ([notes](work/notes/20261127-084059.md))
- The Beretta counts as both a Pistol and an Automatic. ([notes](work/notes/20261127-091546.md))
- Doom pickups appear in dungeons only. ([notes](work/notes/20261127-091736.md))
- A dungeon whose favourite monster is too dear gets an affordable stand-in. ([notes](work/notes/20261127-093608.md))
- Small Daggerfall menus show the paused Doom view behind them. ([notes](work/notes/20261127-091125.md))
- Backspace opens the spellbook and P opens the character sheet. ([notes](work/notes/20261127-023449.md))
- Shields are out of the game. ([notes](work/notes/20261127-054419.md))
- Menu text is drawn at Doom's resolution. ([notes](work/notes/20261127-061016.md))
- Uzis use the Automatics skill. ([notes](work/notes/20261127-081504.md))
- Compared screenshots of Daggerfall Unity and Doomerfall and logged the differences. ([notes](work/notes/20261127-052057.md))
- Daggerfall's HUD messages show at the top of Doom's screen. ([notes](work/notes/20261127-055226.md))
- Typing in Daggerfall text boxes no longer closes the map. ([notes](work/notes/20261127-044701.md))
- Streamed overworld terrain keeps winter snow and natural light. ([notes](work/notes/20261127-043610.md))
- After a rest, Doom waits until townsfolk are placed so nobody jumps. ([notes](work/notes/20261127-045651.md))
- Strength raises melee damage, and Speed scales movement. ([notes](work/notes/20261126-225318.md))
- Jumping and Automatics skill perks. ([notes](work/notes/20261126-200628.md))
- Long operations show a black "Loading..." screen. ([notes](work/notes/20261127-045928.md))
- A distant ring of terrain and trees shows beyond the loaded map. ([notes](work/notes/20261126-213115.md))
- Willpower scales the damage the player takes. ([notes](work/notes/20261127-004045.md))
- Luck gives monster ammo drops a chance of one more. ([notes](work/notes/20261127-034545.md))

## 2026-11-26

- Regular ammo has plain names such as "Bullets" and "Shells". ([notes](work/notes/20261127-032016.md))
- Shops sell Doom ammo. ([notes](work/notes/20261127-005134.md))
- Dungeon entry was verified across dungeon types.
- A new character starts with the gun of their highest weapon skill. ([notes](work/notes/20261126-231433.md))
- Agility speeds reloads and weapon switches and gives a chance to evade damage. ([notes](work/notes/20261126-235534.md))
- Dungeons other than Privateer's Hold can be entered. ([notes](work/notes/20261126-235852.md))
- Trees, rocks and plants stand on the overworld and around towns and dungeon exteriors. ([notes](work/notes/20261126-230950.md))
- Climbing stays engaged on steep stair-like surfaces. ([notes](work/notes/20261126-223019.md))
- The Assault Rifle Chaingun, Minigun and Autocannon are Automatics, never Rifles. ([notes](work/notes/20261126-220430.md))
- The travel map shows its danger word only for dungeons. ([notes](work/notes/20261126-222729.md))
- Privateer's Hold's first room with stairs holds battle rifle Former Humans. ([notes](work/notes/20261126-222235.md))
- Daggerfall remembers Doom pickups the player has taken. ([notes](work/notes/20261126-212713-takenpickups.md))
- Added the Light Carbine, a semi-automatic rifle made from DRLA's Battle Rifle.
- Dropped ammo looks like that ammo and is remembered. ([notes](work/notes/20261126-201527.md))
- A Daggerfall game no longer shows the DRLA class menu. ([notes](work/notes/20261126-184738.md))
- A Doom gun's description lists its weapon types. ([notes](work/notes/20261126-192645.md))
- The arrival wait now covers the dungeon's monster spawn. ([notes](work/notes/20261126-185032.md))
- Main quest dungeons plan at their approved fixed level and story theme.
- The fist is always on hotkey 1.
- Added a "Show damage numbers" option. ([notes](work/notes/20261126-190312.md))
- Marked the semi-automatic DRLA rifles with a rifle tag. ([notes](work/notes/20261126-185032.md))
- The mouse works in Daggerfall menus over fullscreen Doom. ([notes](work/notes/20261126-185033.md))
- Locked doors and lockpicking work, with a Doom minigame. ([notes](work/notes/20261126-lockpick-rethink.md))
- Every ammo tier's pickup and shop pack holds the same amount as Regular. ([notes](work/notes/20261126-180338.md))
- Energy pistols and energy shotguns count for two skills. ([notes](work/notes/20261126-174427.md))
- Added seven new weapon skills, weapon categories and class cards. ([notes](work/notes/20261126-005053.md))
- Doom draws Daggerfall's live fog, town windows glow and winter textures are used. ([notes](work/notes/20261125-202716.md))
- Player max HP now comes from Endurance and level. ([notes](work/notes/20261125-231947.md))
- Guns on the floor show their Daggerfall material in the look label. ([notes](work/notes/20261125-221820.md))

## 2026-11-25

- DRLA's Adaptive skill is removed, and overworld packs under DRLA drop seeded loot. ([notes](work/notes/20261125-230756-adaptive-overworld.md))
- Finished fixed drops: summoned and revived monsters drop nothing, and DRLA's spawners pass on the placed monster's id. ([notes](work/notes/20261125-220115-fixeddrops-finish.md))
- Pickups and drops give stock Doom's ammo amounts. ([notes](work/notes/20261124-233842.md))
- New Game while playing starts over cleanly, and J opens the quest journal. ([notes](work/notes/20261124-233842-menus.md))
- Use and look labels improved. ([notes](work/notes/20261124-233842-uselabels.md))

## 2026-11-24

- The Expanded Inventory mod is built into Daggerfall Unity, with a 4-column player list. ([notes](work/notes/20261124-215049.md))
- Doom's movement keys pan the automaps and the travel map. ([notes](work/notes/20261124-202831.md))
- House interiors get no Doom pickups. ([notes](work/notes/20261124-205249.md))
- Putting an item on a hotkey clears its other hotkeys. ([notes](work/notes/20261124-202337.md))
- Debug messages show on screen only with the `dd_debugmessages` setting. ([notes](work/notes/20261124-202353.md))
- Ammo shows in Daggerfall's inventory, and the change-ammo key plays DRLA's reload. ([notes](work/notes/20261124-195226-ammoinv.md))
- Privateer's Hold armies are humanoid only. ([notes](work/notes/20261124-202353-mainquestlevels.md))
- Moved bridge and Daggerfall test hooks out of the main classes into their own files. ([notes](work/notes/20261124-191013.md))
- Daggerfall runs on the launcher's private desktop and never locks the cursor. ([notes](work/notes/20261124-195345.md))
- Doom's Use is the only interact key. ([notes](work/notes/20261124-195226.md))
- Doom guns carry a Daggerfall material that scales damage. ([notes](work/notes/20261124-190702-doommaterial.md))
- The hidden Daggerfall world uses much less memory and causes fewer hitches. ([notes](work/notes/20261124-191013-nodraw.md))
- Doom's main menu stays shut during New Game, and Escape asks to abandon the character. ([notes](work/notes/20261124-195345-newgameesc.md))
- Converted places are lit where Daggerfall lights them. ([notes](work/notes/20261124-124736.md))
- The converter no longer turns enemy markers into action records. ([notes](work/notes/20261124-130608.md))
- A plain Daggerfall save loads from Doom's title, and map changes autosave again. ([notes](work/notes/20261124-113528.md))
- Quest gold and magic item rewards use reward level 20 in a Doomerfall session. ([notes](work/notes/20261124-130536-questrewards.md))
- Researched shop and town levels (research only). ([notes](work/notes/20261124-124736-shop-levels.md))
- The overnight verifier now fails test logic added to game classes and plain rule breaks.
- The ammo system: Daggerfall calculates the damage bonus, and ammo can be picked up in Daggerfall's inventory. ([notes](work/notes/20261124-083825.md))
- Doom ammo shows as stacks in Daggerfall's inventory with the owner's weights and prices. ([notes](work/notes/20261124-075147.md))
- Doom guns show their own picture in the inventory. ([notes](work/notes/20261124-071038-gunicons.md))
- DRLA one-shot guns reload by themselves. ([notes](work/notes/20261124-072401.md))
- The hotkeys menu looks like Daggerfall's inventory. ([notes](work/notes/20261124-071038.md))
- Health pickups follow Daggerfall's max HP. ([notes](work/notes/20261124-071606.md))

## 2026-11-23

- Daggerfall's own windows now show in Doom. ([notes](work/notes/20261124-044747.md))
- The play installer builds the play data from this checkout's converter and item tool. ([notes](work/notes/20261124-033918.md))
- Townspeople appear inside their houses when the player enters. ([notes](work/notes/20261124-004803.md))
- Use on a shopkeeper opens Daggerfall's own service menu inside Doom. ([notes](work/notes/20261124-002144-shopmenu.md))
- Daggerfall's guards become hostile Doom bots after a crime. ([notes](work/notes/20261123-233427.md))
- The player can climb steep surfaces. ([notes](work/notes/20261124-002144-climb.md))
- Dungeons and buildings get seeded health and cheap ammo pickups. ([notes](work/notes/20261124-002311-pickups.md))
- Treasure, corpse loot and enemy drops roll from fixed seeds. ([notes](work/notes/20261123-233755-lootseeds.md))
- The travel map shows a danger word for each place. ([notes](work/notes/20261124-002814.md))
- Doom guns taken with Use go to Daggerfall's inventory and fill hotkey slots. ([notes](work/notes/20261124-002144.md))
- Trapdoor shafts get their floor at the base of the hidden pillar. ([notes](work/notes/20261124-003059.md))
- Fixed the oversized ground loot sprite, which came from the item gallery test map. ([notes](work/notes/20261124-002311.md))
- Daggerfall computes each location's area level at runtime. ([notes](work/notes/20261123-233755-arealevel.md))
- Info on a building door works like Daggerfall's. ([notes](work/notes/20261123-233755-infovanilla.md))
- Number keys 1 to 0 swap Doom guns held in Daggerfall's hotkey table. ([notes](work/notes/20261123-233611.md))
- Use on a stationary NPC opens Daggerfall's talk window. ([notes](work/notes/20261123-233304.md))
- Daggerfall holds Doom items picked up with Use. ([notes](work/notes/20261123-223740.md))
- Each town's wanderers come from a fixed seed, follow schedules and stay dead. ([notes](work/notes/20261123-215225-townspeople.md))
- A Doom key runs Daggerfall's Info interaction. ([notes](work/notes/20261123-225143-info.md))
- Crouching shows "Sneaking", and Use then runs Steal mode. ([notes](work/notes/20261123-225143.md))
- Each slain Doom enemy rolls a real Daggerfall drop. ([notes](work/notes/20261123-212059-drops.md))
- Fixed the in-dungeon test harness that never ran. ([notes](work/notes/20261123-223511.md))
- Proposed how dungeon area levels are assigned (proposal only). ([notes](work/notes/20261123-225515-area-level-proposal.md))
- The converter finds every hinged trapdoor from Daggerfall's data. ([notes](work/notes/20261123-212059-trapdoors.md))
- Use on a loot pile or furniture container opens Daggerfall's own window. ([notes](work/notes/20261123-221130.md))
- Agent launches are quiet, on a private desktop and muted. ([notes](work/notes/20261123-215225.md))
- Added the owner's design rules and work tracking docs.
- Checked the reported "Privateers Hold" location in the wilderness and found it is not a desync. ([notes](work/notes/20261123-212059-location.md))
- Only health and ammo pick up by touch, and everything else is taken with Use. ([notes](work/notes/20261123-212059-autopickup.md))
- The installer rebuilds UZDoom from its own checkout.
- Daggerfall publishes the character sheet to Doom.
- Stationary NPCs appear in Doom with their real sprites.
- The installer uses the NPC converter output and replaces the whole data folder.
- Monsters in converted dungeons have stable IDs, and kills are recorded in Daggerfall.
- The main launcher always loads DRLA, DRLA Monsters and DRLAX.
- A new character no longer inherits the last character's dead monsters.
- One press on a town door stays pending while the interior converts.
- Doom's New Game runs Daggerfall's real character creation.
- A new character no longer inherits the last character's taken loot, and New Game survives Daggerfall stalling.
- The installer assembles one playable folder.
- Transitions between town and interior are faster.
- Render section building and map checksums also run on stock maps.
- Interact moves a treasure pile in a dungeon into Daggerfall's inventory.
- Going town, dungeon, town, dungeon no longer draws the town's mesh over the dungeon.
- The bridge definitions are generated from one header.
- The 7 main quest trapdoors in Wayrest and Lysandus' Tomb now work.
- Daggerfall's hidden player follows Doom at 10 Hz.
- Audited the code quality (notes only). ([notes](work/notes/20261123-170733.md))
- Researched climbing (notes only). ([notes](work/notes/20261123-171304.md))
- Wilderness terrain height now matches the town meshes.
- Doom's map key opens Daggerfall's town map, automap or travel map.
- Fixed door 15 test and made 3 secret door panels swing open.
- Daggerfall follows the player through building and dungeon doors.
- The Open Inventory control shows Daggerfall's real inventory inside Doom.
- Daggerfall items display at 75% world size.
- Surveyed the Daggerfall data and quests (notes only). ([notes](work/notes/20261123-154554.md))
- Fast travel through Daggerfall's real travel map moves both games to the same place.
- Both games save synchronized.
- Both games load synchronized.
- The death screen offers Load Last Save, Load Game and Main Menu.
- Dungeons show animated textures and ordinary flats such as torches and plants.
- All 311 Daggerfall items exist as actors in a test gallery.
- Researched startup and saving (notes only).
- Position sync, Daggerfall's real travel map and HP sync work between the games.
- Dungeons got tilted and flipped doors, doors that block like Daggerfall's, and a traversal report.
- Synchronized saving was merged at the owner's request, passing checks against a scripted Daggerfall stand-in.
- Town buildings got roof-height colliders with real slopes.

## 2026-11-22

- The bridge core lets UZDoom and Daggerfall Unity exchange messages and shared state through the launcher.
- Closed-door parity stages use swinging doors, dungeon water is swimmable, and Daggerfall action objects move.
- A native launcher runs both games in one Job Object and closes both when either exits.
- Our own Doomerfall mod adds "Open Fast Travel" and "Open Inventory" controls.
- The project was renamed to Doomerfall.
- The overworld stitches to generated towns, and Daggerfall locations convert and load during play with a disk cache.
- Added `work/todo.md` for owner-approved work that is ready to run automatically.
- Carts, hedges and some furniture no longer pick up the wrong textures (not merged).
- Real Daggerfall terrain streams around the player at 75% scale (not merged).
- The full City of Daggerfall and nearby terrain run as a Doom map (not merged).
- DRLA, DRLA Monsters and DRLAX run on stock Doom E1M1 with no engine changes.
- Generated sectors follow Daggerfall's real wall edges and sloped planes.
- The dungeon converter and comparison tools default to 75% world scale.
- Doors are separate objects that show the real Daggerfall model and swing on a hinge.
- UZDoom launched with `-noactivate` stays off-screen and does not take focus.
- Daggerfall maps use 75% world scale, and the player keeps stock Doom size with a 21-wide collision box.
- Measured Daggerfall and Doom player sizes and added a two-way collision comparison test.
- Generated maps can draw Daggerfall's real meshes and textures over invisible Doom collision.
- Tested the terrain treadmill, and it fit within one 60 FPS frame on a simple route.
- Fixed false walls found by the dungeon comparison test.

## 2026-11-21

- Built the dungeon converter from real Daggerfall dungeon data, with an automated map check.
- Researched how to convert Daggerfall's world and recorded the open design questions.
