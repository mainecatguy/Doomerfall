# 2026-12-12: Inbox triage (settled items)

Source: `work/questions-unchecked.md`, game designer, answer pass then challenge pass. Verdicts below are the final ones
after the challenge. Items that still need the owner are not here; the Product Owner lists them.

How to read the verdicts:
- **Follows clearly / Overtaken:** rests on the owner's words or a card he approved, as cited.
- **Designer's call:** common sense by the game designer (Claude), **not** an owner decision. The owner can overrule any.
- **Engineering:** the player would not notice.

## Follows clearly

- **20261208-050421-r1 tinted frames barely recoloured:** accept as is. `work/queue/materialtint/done/04.opus.exact-port.md`:
  the owner reviewed every frame of the 191 DRLA guns in every material and accepted the method; output must match it.
  The engine covers about 30 more guns that were outside that review: play-test list.
- **20261209-174109-r1 Giant Scorpion leader:** stays the Spider Mastermind, standing alone if it must.
  [20261206-quest-leader-overspends-owner](20261206-quest-leader-overspends-owner.md): "Let the leader overspend if
  necessary then. It works." What counts as a close match is the agent's judgement (questsfull 02 card, owner 2026-12-02).
- **20261210-235430-r1 small-bullet puff group:** the Flamethrower and energy guns stay out. Owner (heat 02 card,
  follow-up 6): "guns that shoot small bullets".
- **20261212-084855-r1 close key on forced answers:** does nothing; the player must answer. `gamedesign.md`: dialogue,
  quests and court "follow Daggerfall's rules", and Daggerfall sets `AllowCancel = false` on those windows.
  **Confirmed by the owner, 2026-12-13:** "answer windows is approved, menu closing needs to be blocked on questions that have a mandatory
  yes/no answer and no default"
- **20261212-093945-r1 picking building doors:** as built: lockpick item, minigame, Daggerfall's exterior chance, a miss
  can break a pick, success counts as breaking in. Owner decisions in
  `work/queue/lockpick/done/01.opus.locked-doors-and-lockpicking.md` (2026-11-25): "Covers exterior building doors"; "With
  no lockpicks, using a locked door shows the locked message only." Crime:
  [20261127-triage-q14-picking-crime](20261127-triage-q14-picking-crime.md). Raised from Leans in the challenge.
- **20261212-100715-r1 saves from before the ledger change:** need not load. `test-procedures.md` (owner, 2026-12-02):
  "Saves from older versions do not need to load".
- **20261212-122335-r1 dungeon saves after a map rebuild:** same line. The rethink is
  `work/backlog/town-cache-version-key.md`.
- **20261212-115319-r1 crowd spells on the Cyberdemon and Spider Mastermind:** affected for half the seconds. The design
  that [20261205-crowd-control-spells-owner](20261205-crowd-control-spells-owner.md) names as the full design says
  "bosses, minibosses and pack leaders are affected for half the seconds. Titans and quest foes are immune."
  *Challenge:* the 2026-12-09 addition ("the nearest monsters ... that Doom's splash would reach") is about where the spell
  reaches, not who is hurt; a blast reaches a Cyberdemon and does nothing to it. Kept.
- **20261212-150241-r2 BFG 9000 dungeon rate:** keep weight 4, the same as the uncommon Nuclear BFG.
  [20261210-ui-encounter-batch-owner](20261210-ui-encounter-batch-owner.md): "uncommon tier everywhere".
- **20261209-174109-r1 house quest leaders, Arachnotron part:** no Arachnotron may lead in a house. Owner
  ([20261206-house-quest-leaders-smaller-owner](20261206-house-quest-leaders-smaller-owner.md)): "Don't spawn an
  arachnotron, that's a bit too big. Anything smaller should be okay." **The build breaks this with DRLA:** the limit is
  radius 64, but DRLA's Arachnotron has radius 58 (`ArachnotronBase.txt`), so it still leads Spider and Dreugh quests in
  houses (run notes `work/notes/20261209-174109.md`, lines 52-53).
  **Overruled by the owner, 2026-12-13:** "House quest leaders throw this card away. I didn't mean this is a problem." The build stays as it
  is.

## Delegated by the owner; report the choice to him

- **20261212-141557-r1 Soul Trap has no Chance roll, and the soul is lost with no empty gem:** keep.
  [20261204-soul-trap-low-priority-owner](20261204-soul-trap-low-priority-owner.md): the agent "picks something and reports
  back what it picked". *Challenge:* Daggerfall keeps the monster alive at 1 HP when no gem is free, so this differs, but
  an unkillable monster in a Doom pack would be worse and the message "You have no empty soul traps!" explains it. Kept.
- **20261212-141557-r1 soul value scale:** keep 30 enchantment points per encounter point, capped at 8000 (Imp 39, Baron
  264, Cyberdemon 1290). The same decision leaves it to the agent to propose and report.

## Overtaken by later answers or work

- **20261206-191052-r1 convert a gun's frames early:** the owner answered "yes it should" (materialtint 02 card, "Prefetch on
  inventory add and save load"). **Only partly built:** taking a gun queues its whole set
  (`DoomerfallDoomItems.cs:501`, `dd_tint.cpp DD_TintPickupArt`), and a shop or reward gun is queued only when its picture
  is drawn. A save load asks for nothing outside a test flag (`DoomerfallDoomItems.cs:363`). Needs a card.
- **20261206-191052-r1 tint speed with AVX2:** replaced by materialtint 05 and 06 (done).
- **20261208-221208-r1 54 or 56 body height:** settled in `work/refinement/playercollision-01`: 54 against geometry, 56 for
  hits and view, from [20261204-daggerfall-body-vs-geometry-owner](20261204-daggerfall-body-vs-geometry-owner.md).
- **20261209-223238-r1 heat cap, cooling, max heat:** hard cap, cooling at the same speed, per-gun values
  (`work/refinement/heat-02-per-gun-heat-values.md`, owner's words and answers).
- **20261210-204903-r1 stronger steady shimmer:** no. Owner (heat 02 card): "if anything the full heat effect is a bit too
  extreme right now".
- **20261210-204903-r3 muzzle points:** not now. Owner (same place): "this isn't a problem I had visually".
- **20261210-220717-r1 puff pulse strength:** replaced by later follow-ups; part of the owner's heat look pick.
- **20261210-235430-r1 Longhorn's own puff group:** built (`review\heat-02\README.txt`).

## Designer's calls (common sense, not the owner's; he can overrule)

- **20261212-150803-r1 weather:** seed each climate's weather from climate and in-game day, so the same day has the same
  weather in every game. In the spirit of [20261204-deterministic-world-seeds-owner](20261204-deterministic-world-seeds-owner.md)
  ("Daggerfall's random shit should be made to be fixed-seed-deterministic"), which does not name weather. *Challenge:*
  lowered from Follows clearly for that reason. The worry that a fix changes how often weather shifts is unfounded: the
  30-second poll is commented out (`WeatherManager.cs:153`). Weather is rolled at a new game, once a day, and on
  arriving in another climate (line 519). Low priority.
- **20261209-174109-r1 house quest leaders, height part:** also nothing taller than a stock Arachnotron (64). "Anything
  smaller should be okay" does not describe a 110-tall Cyberdemon, and the owner asked for "a reasonable decision here".
  **Dropped with the Arachnotron fix (owner, 2026-12-13):** no height limit.
- **20261206-191338-r1 soft steps on dirt cave floors:** yes, later, by a table of Daggerfall floor textures. The footsteps
  card (`work/queue/demo/done/03.opus.footsteps-by-ground.md`) already counts dirt as soft. Today's place rule stays
  meanwhile. Low priority.
- **20261206-191338-r1 steps while riding:** no walking steps while mounted. The question's premise was wrong: Daggerfall
  Unity does play hoof and cart sounds (`TransportManager.cs`). Which riding effects Doom gets is already open in
  `work/backlog/horseback-riding.md`; hoof and cart sounds belong there.
- **20261206-212133-r1 half-size perk text:** keep; play-test at 1080p.
- **20261210-235430-r1 heat shimmer while paused:** freeze it (`dd_heat_game_time 1`); a paused game should look frozen.
- **20261210-220717-r1 Nuclear Onslaught's shared heat:** accept one heat number, drawn only on the firing gun.
- **20261212-105532-r1 arrows:** become the same number of Regular bullets; quest arrows stay arrows.
- **20261212-130305-r1 lockpick targets on building doors:** as built, 1-5 over the building's own lock range (0-10). Card
  lockpick 06: "lock value, linear over its real range". Daggerfall's exterior formula gives no level bonus, so a low
  building lock is harder than the same number in a dungeon.
- **20261212-121915-r1 quest offers:** keep one offer per giver, place and in-game minute.
- **20261212-150241-r1 / -r3 quest reward gun kinds:** keep the kind lean for other weapons, none for the Dai-Katana. The
  owner's rule, that no reward always becomes a BFG, is met.
- **20261212-141621-r1 Walpurgis art for Poison and Magic spells:** use it when installed, Schism otherwise.
- **20261212-152145-r1 monsters facing archways:** hinged doors only; random facing is the owner's fallback
  ([20261210-ui-encounter-batch-owner](20261210-ui-encounter-batch-owner.md)).
- **20261212-105217-r1 Gun Test dummy that fights back:** the agent's choice, per its card; keep the Baron.
- **20261212-124604-r1 Magic Test stand-in monsters:** the agent's choice, per its card; keep them.

## Engineering

- **20261208-120154-r1 Nanomachic wide frames:** keep the engine as is; clipping would show on widescreen.
- **20261208-141947-r1 tint cache:** fill as guns appear; two workers allowed (materialtint 06 allows "more than one
  worker"); do not store whole frames on disk (3-5 GB).
- **20261208-232553-r3 black UI overnight:** machine state, not design; likely
  `work/oversights/20261204-paired-tests-need-nvidia-display.md`.
- **20261212-142322-r1 corpse loot:** one in-game minute is fine; it matches encounter rolls.

## Moved to the owner by the challenge

- **20261209-230913-r1 AbyssLSoul2:** was Follows clearly (keep blocked). It hides at 20% opacity, while two monsters that
  dip to 10-12% (Nightmare Imp, BlackSpectre2) are undecided, so the same line settles all three. It stays blocked until then.
