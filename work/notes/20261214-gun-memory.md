# Why one gun's pictures take several hundred MB

Report for the owner, 2026-12-14. Report only: no game code changed.

## Short answer

- You are right, something was done wrong. The Widowmaker holds about **560 MB** in one metal with one ammo (measured). The same data stored
  sensibly is about **14 MB** (computed).
- **It is not all metals and ammos at once.** Each look (one metal with one ammo) is drawn when you first hold it. But every look you have used is
  then kept, about 125 MB each for the Widowmaker (measured), and nothing frees it while you only switch guns or ammo.
- **Mistake 1: empty space.** Every firing frame is stored as a full 640x480 picture, and the Widowmaker's gun fills about 1.5% of that. Each
  firing frame also keeps three more full-size working pictures ("layers") after the gun is drawn, when they are no longer needed.
- **Mistake 2: the gun's little screen is treated as muzzle flash.** The Widowmaker has only 8 real firing pictures. The other 98 "firing frames"
  are a 22x14 pixel animated screen on the gun. Each one is blown up into four full-size pictures.
- Mistake 2 also draws wrong: Silver, Moonstone, Ebony and Daedric ammo recolour the screen and garble its text (seen in the Python reference the
  game matches; not looked at on screen).
- **What I'd do:** store only the part of each picture that has gun in it, stop treating the screen as a flash, and enforce a memory limit on the
  guns you hold. That takes the Widowmaker from about 560 MB to under 70 MB, and should make it draw faster, not slower.

## How this was measured

- **Stock run:** the merged engine (`merge-gunflash`), `-ddflashtime sweep=RLWidowmakerSMG`, process memory sampled every 20 ms.
- **Counting build:** the same code plus temporary counters on every C++ allocation, built in `D:\dev\DoomDaggerfall-build\gunmemory`. Not committed;
  the patch is `instrumentation.patch` there. Four runs: the Widowmaker in several looks, all 97 flash guns (two runs), and a 100-second play run.
- All on DOOM.WAD E1M1 with the DRLA set, no Daggerfall, 14 drawing threads, private config and cache. Logs: `...\gunmemory\runs\<run>\run.out`.
- "Private" is what Windows charges the process. "Live" is what the code has allocated and not freed. MB = 1024 x 1024 bytes.

## 1. What is in memory for one Widowmaker, one metal, one ammo

Steady state, after the gun is drawn (run `widow`, Daedric metal, Adamantium ammo). All measured.

| What | Size of each | How many | Total MB | How long it lives |
|---|---|---|---|---|
| Layers: gun, flash and halo pictures (`Prep::d`) | 640x480x4 = 1.17 MB | 106 x 3 | **372.7** | Until another gun is drawn and the layer total is over 256 MB |
| Finished firing pictures (`Entry::px`) | 1.17 MB | 106 | **124.2** | Whole session, in practice (section 2) |
| Finished other pictures | own size | 18 | 0.3 | Same |
| Drawing scratch kept by the 14 threads | about 4 MB a thread | 14 | about 53 | Whole session, shared by all guns |
| Metal analysis of normal frames | | | 4.7 | As the layers |
| Contents of the two cache files (`.ddfl`, `.ddtc`) | | | 4.7 | Whole session, no limit |
| Light lists and resize lookups | | | 0.7 | As the layers |
| **Total for the gun** | | | **about 560** | |

**Against process memory (measured):** private memory went from 746 MB before the gun to 1340 MB after, **594 MB more**. The counters explain 561 MB
of that; the rest is heap overhead and freed memory not yet given back.

**At the peak**, while drawing it with nothing cached, 710 MB was live for the gun (process peak 1479 MB):

| At the peak | MB |
|---|---|
| Layers finished so far | 317 |
| **Temporary** work on the layers still being made, 14 at once | about 210 |
| Finished pictures | 119 |
| Drawing scratch | 57 |
| Analysis, cache files, decoded sprites | 8 |

With the layers already on disk there is almost no extra peak (647 MB live against 645 after).

**The earlier figures:** the review's 1083 MB for the Combat Shotgun was almost certainly not that gun: in my run the game
reached 1087 MB while loading, before any gun was drawn, then fell back. So the Widowmaker's real cost is about 600 MB, close to the review's 580 by luck. Its 1666 MB peak came from
three draws in a row; my repeat on the same engine peaked at 1484. I did not itemise that run.

**Graphics card:** extra to the above. A picture is uploaded only when first shown: about 1.6 MB each with its smaller copies (computed). In the play
run 24 of the 106 were shown, and card memory rose from 164 to 194 MB (measured, coarse). All 106 would be about 174 MB (computed).

## 2. Are all metals x ammos held at once?

**No.** A "set" is one gun in one metal with one ammo, made when you first hold it (`DD_TintWeaponSprite`, `SetFor`, `WaitSet`). Within a set, **all
124 frames** are drawn at once, shown or not.

| Widowmaker, looks used | Pictures (measured) | Private memory (measured) |
|---|---|---|
| 1 (Daedric metal, Adamantium ammo) | 124.5 MB | 1321 MB |
| 2 (reload to Daedric ammo) | 249.0 MB | 1448 MB |
| 3 (then Ebony metal) | 373.4 MB | 1577 MB |

Layers are shared by all looks of a gun, so a new look adds only its pictures. All ten ammos in one metal would be about 1245 MB (computed).

**When pictures are freed:** there is a 256 MB limit, but the only call to `Evict` is in `WorldFrame` (`dd_tint.cpp` line 1174), when a coloured gun
**on the floor** is first drawn. Switching guns or ammo never checks it. Even then, only sets unused for 60 seconds go. The table shows 373 MB held
over the limit. From the code; I did not run a session long enough to watch it never free.

**When layers are freed:** when another gun is drawn and the total is over 256 MB. The gun being drawn is never counted out, so one Widowmaker sits
over the limit at 378 MB. In the play run its layers went when the Storm Uzi was drawn.

**Several guns (play run, measured):** Pistol, Double Shotgun, Widowmaker, Storm Uzi, Sniper Rifle, Chaingun and Combat Shotgun, own look, one ammo:
- 180 MB of pictures, 124 of them the Widowmaker's.
- Private memory was 429 MB above the start while the Widowmaker was held, and about 245-270 MB above after switching away.
- With three ammos used on each gun, pictures would be about 540 MB (computed).

## 3. How many frames the Widowmaker really has

| Frames | Count | What they are |
|---|---|---|
| Real firing pictures (`WSMG` C to J) | **8** | 2 for the main shot, 6 for the spider launch |
| The gun's screen (`WSMX`, `WSMS`, `WSMF`, `WSMN`, `WSMQ`) | **98** | 22x14 or 22x15 pixels, one animation per alt-fire mode |
| Gun at rest and static flicker (`WSMG` A, Y, Z) | 3 | |
| Reload frames (`WSMG` L to V) | 11 | All drawn identical to frame A (measured) |
| Floor pictures and a blank | 4 | Two belong to parent classes, not this gun |
| **Total** | **124** | 113 distinct |

- **Why the screen counts as firing:** the code calls any frame marked `Bright` a firing frame (`PlanFiring`; the Python's `firing_pairs` has the same
  rule). DRLA marks the screen Bright because it glows. The mod's own comment says the gun "(ab)uses" its flash state for this.
- **What happens to each screen:** the splitter pastes the whole resting gun behind it, so a 22x14 screen becomes a 62x75 gun picture on a 640x480
  canvas, stored four times.
- **Frames not shown:** 67 of the 98 screens belong to the Sniper, Firestorm and Nano modes, seen only in those modes. The play run showed 24 of 106.
- **Duplicates:** only the 11 reload frames, at 18 kB each. They do not matter.

## 4. How big the artwork is

Everything is stored at 4 bytes per pixel. A firing frame holds four pictures (one finished, three layers), so 16 bytes per canvas pixel. The canvas is
1,228,800 bytes; a Widowmaker screen frame's gun box is 18,600 (1.5%), and the screen itself 1,232 (0.1%).

Measured over all 97 flash guns, one look each in Daedric metal. "Cropped" is the measured box around the pixels that are not empty.

| Gun | Finished pictures now / cropped | Layers now / cropped | Metal analysis | Whole gun now* | Whole gun cropped* |
|---|---|---|---|---|---|
| **Widowmaker (worst)** | 124.5 / 2.2 MB | 372.7 / 2.0 MB | 4.7 MB | 507 MB | **14 MB** |
| Storm Uzi (second) | 24.0 / 6.9 MB | 14.1 / 1.2 MB | **82.4 MB** | 128 MB | 98 MB |
| Shredder Shotgun (third) | 26.2 / 0.7 MB | 63.3 / 0.1 MB | 10.2 MB | 101 MB | 12 MB |
| **Median (High Power Marksman Pistol)** | 5.6 / 0.6 MB | 7.0 / 0.1 MB | 8.8 MB | 22 MB | 10 MB |
| All 97 together | 690 / 89 MB | 1276 / 30 MB | 1097 MB | 3209 MB | about 1350 MB |

\* Includes lists and cache file contents; leaves out the shared thread scratch. Cropped totals are computed from the measured parts.

If the layers and analysis were also freed after drawing, the Widowmaker would need about 7 MB and the Storm Uzi about 15 MB (computed).

**For most other guns the metal analysis is the biggest part.** Cropping does not shrink it; freeing it after use does.

## 5. Was something done wrong?

**Yes.** In order of cost:

1. **Whole-canvas storage.** The Python reference works on 640x480 canvases so frames line up, and the port copied that to match it exactly. That is
   fine for working, not for keeping. The cache *file* already stores the layers cropped (2.3-2.6 MB); the game expands them again and keeps the
   expanded copy. Parts 3 and 4 noted this ("part 4 should ... store layers sparsely"); part 4 listed it as the next step and ran out of budget.
2. **Every Bright frame treated as a muzzle flash.** Nobody noticed that 98 of the Widowmaker's 106 are its screen. Part 4 spent much of its effort on
   the Widowmaker's "many firing frames" without asking what they were.
3. **Layers kept after drawing.** They are kept so the next ammo or metal is faster. They are **not needed** once a gun is drawn, and can be read back
   from the small stored copy.
4. **The limit is not applied to guns in hand,** and does not count cache files or thread scratch. The 256 MB was chosen when a set was small (the
   `materialtint` 02 card reckoned about 450 median sets would fit); full-size firing pictures broke that sum.

**Do the finished pictures need keeping?** For the look in hand, yes: the card asks for each frame when it is first shown. For looks you are not
using, no. They can be redrawn in about 40-60 ms for the Widowmaker if its layers are still in memory, 90-100 ms from disk (earlier notes).

## 6. Options

Savings are for one Widowmaker look (507 MB without thread scratch). Computed from the measured parts; nothing was built.

| | Option | Widowmaker after | Other guns | Speed | Size of change |
|---|---|---|---|---|---|
| A | **Treat the screen as a screen:** colour it with the gun's metal, no flash work | about 48 MB (saves 460) | Little; a few guns have similar frames | Much faster: 8 frames to draw, not 106 | Small. Needs a rule for which frames are not shots, in the Python and the engine. **Changes the picture**, so it is your call |
| B | **Store only the gun's box,** for layers and finished pictures | about 14 MB (saves 493) | Median 22 to 10 MB; Shredder 101 to 12 | Should be faster: limiting work to the used rows already took a reload from 52 to 40 ms | Medium: most drawing steps in `dd_flash.cpp`, and the picture's size and offset. Pixels should stay identical |
| C | **Free layers and analysis after drawing** | about 129 MB (saves 378) | Storm Uzi saves 97 MB | Reloads slower: about +45 ms on the Widowmaker today, so over your 80 ms. Small if done after A or B | Small |
| D | **Enforce the limit on guns in hand,** and count everything | Same for one look; saves 125 per extra look | Bounds the whole session | Going back to a freed look costs one redraw | Small |
| E | Free the threads' scratch when idle | Saves about 53 once | Same | Slight cost per draw; not measured | Small |

**Recommended: B, then A if you agree to the picture change, and D.** B fixes the actual mistake for every gun and needs no decision about looks. A
removes pointless work and fixes the garbled screen. D stops a long session growing. Then measure, and do C for the Storm Uzi type of gun if it still
matters. With A, B and D, the Widowmaker should be about 14 MB plus the 53 MB shared scratch.

## Separate problems noticed

- **The Widowmaker's screen is drawn wrong.** 20 of the 98 screens (the standard mode's scrolling text) are taken for flame and recoloured by ammo. With
  Silver it turns blue; with Silver, Moonstone, Ebony and Daedric the text is garbled. Seen by drawing `WSMXM0` with the Python reference, which the
  engine matches exactly. Not looked at in the game.
- **The screen frames carry a whole resting gun,** drawn over the real one. During the spider launch, when the gun moves, the resting gun would cover
  the moving one. Seen by combining Python pictures; not looked at in the game.
- **Other guns have Bright frames with no flash found in them:** Shredder Shotgun (10), High Power Minigun (6), Judge of the Dead (3), Assault Rifle
  Battle Rifle (2, scope overlays), Focused Double Shotgun (1), Marksman Rifle (1).
  Frames shared by several guns are counted under one gun only. I did not check whether any is drawn wrong.

## Not verified

- The options' savings are computed and their speeds are estimates. Nothing was built.
- That pictures are never freed while only switching guns is from the code, plus seeing 373 MB held over a 256 MB limit.
- The play run used the guns' own look and one ammo, because metals and reloads need Daggerfall or the Doomerfall mod. Metal looks were measured through
  the test path, which draws sets with the same code.
- Times in my runs are not useful: six other agents were using the machine. The times above are from the earlier notes.
- Card memory was sampled about every 5 seconds and includes everything the game uploads.
