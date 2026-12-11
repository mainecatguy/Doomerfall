# Skill gain sound options (research, 2026-12-05)

No game code changed. Candidate files are in `D:\dev\DoomDaggerfall-build\sound-candidates\skill-gain\` (outside the repo).
I could not listen to them; the one-line descriptions come from the source names and lengths, so judge by ear.

## 1. What plays now

Every ordinary skill gain plays **Daggerfall sound clip 32, `SoundClips.ArenaFanfareLevelUp`** (2.29 s, a fanfare from DAGGER.SND).

- `daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallPerks.cs` lines 165-176: when any skill value rises, `SkillPointSound()` sends `uisnd 32` to Doom. The sound is sent once per batch of gains, and it waits until Doom has arrived if fast travel is running. Added in commit `de8ea50c` (2026-11-27, "Skill point: Doom plays Daggerfall's skill point sound").
- Doom side: `UZDoom/src/playsim/dd_weather.cpp` (`PlayUiSound`, the `uisnd` handler) plays the clip.
- Commit `3dc1cfbc` (2026-12-01, "Skills rise the moment they are earned") moved skill raising out of `PlayerEntity.RaiseSkills` into `DoomerfallSkillsNow.cs` and `DoomerfallSkillXp.cs`. That is why gains happen right away now, so the sound is heard far more often.
- The same clip 32 also plays for the "You are now a master of..." case (primary skill reaches 100): `DoomerfallSkillsNow.cs` line 83 (commit `3dc1cfbc`) and `DoomerfallSkillXp.cs` line 91 (commit `30dbd84f`, 2026-11-27).

To change the sound for ordinary gains, the one constant to change is `SkillPointClip` in `DoomerfallPerks.cs` (any `SoundClips` value). A non-Daggerfall sound would need a new Doom-side sound name instead.

## 2. Stock Daggerfall Unity

Stock DFU played **no sound** for an ordinary skill increase. The only skill sound was the same fanfare (clip 32) when a primary skill reached 100, next to the "You are now a master of..." box in `PlayerEntity.RaiseSkills`. This is also what the comment in `DoomerfallPerks.cs` says. (The separate character-level-up sound, `SoundClips.LevelUp`, clip 96, plays from `DaggerfallCharacterSheetWindow.cs` line 374 when the player levels up. It is not a skill sound.) So the fanfare on every skill point is a Doomerfall addition (owner request, 2026-11-27).

## 3. Candidates

Folder: `D:\dev\DoomDaggerfall-build\sound-candidates\skill-gain\`. Daggerfall clips are raw 8-bit 11025 Hz audio from `GameResources/DAGGER/ARENA2/DAGGER.SND`, where clip number is the record number. I assumed that matches DFU's `SoundClips` numbering, and clip 32's length of 2.29 s is consistent with a fanfare.

| File | Source and original name | Length | Description |
|---|---|---|---|
| `00-daggerfall-clip032-ArenaFanfareLevelUp-CURRENT.wav` | Daggerfall clip 32 | 2.29 s | The current sound, for comparison. Brass fanfare. |
| `01-daggerfall-clip096-LevelUp.wav` | Daggerfall clip 96, LevelUp | 3.76 s | Daggerfall's character level-up jingle. Long, and would clash with the real level-up. |
| `02-daggerfall-clip077-FanfareSolo.wav` | Daggerfall clip 77, FanfareSolo | 2.27 s | Single-instrument fanfare. Similar to the current one but sparser. |
| `03-daggerfall-clip107-Bells.wav` | Daggerfall clip 107, Bells | 2.76 s | Bell ring. Soft and pleasant, long tail. |
| `04-daggerfall-clip074-AmbientGoldPieces.wav` | Daggerfall clip 74, AmbientGoldPieces | 0.99 s | Coins jingling. Short, a reward cue. |
| `05-daggerfall-clip086-SpellImpactMagic.wav` | Daggerfall clip 86, SpellImpactMagic | 0.76 s | Magic sparkle or whoosh. Short. |
| `06-daggerfall-clip083-CastSpell3.wav` | Daggerfall clip 83, CastSpell3 | 0.95 s | Spell-cast shimmer. Short. |
| `07-doom-DSGETPOW.wav` | DOOM.WAD, DSGETPOW | 0.72 s | Doom's powerup pickup. Rising "got it" tone. |
| `08-doom-DSITEMUP.wav` | DOOM.WAD, DSITEMUP | 0.20 s | Doom's small item pickup blip. Very short and subtle. |
| `09-doom-DSWPNUP.wav` | DOOM.WAD, DSWPNUP | 0.53 s | Doom's weapon pickup. A bit mechanical. |
| `10-drla-DSUNIQUE.wav` | DRLA, `sounds/misc/DSUNIQUE` | 1.92 s | DRLA's unique-item find cue. Reward sting. |
| `11-drla-DSSOULPK.wav` | DRLA, `sounds/misc/DSSOULPK` (ogg) | 0.92 s | DRLA's soul pickup. Magical pickup tone. |
| `13-drlax-FACHIEVE.wav` | DRLAX, `sounds/misc/FACHIEVE.ogg` | 1.75 s | DRLAX achievement sound. The closest to "you got better". |
| `14-brutalhexen-LEVELUP.wav` | Brutal Hexen pk3, `SOUNDS/LEVELUP` | 0.83 s | Brutal Hexen RPG level-up cue. Short and made for the purpose. |
| `15-schism-RSUp.wav` | Schism, `Sounds/ITEMS/RSUp` (ogg) | 0.70 s | Schism item-up sound. Short pickup chime. |

Numbers 12 and 16 are unused. I dropped DRLA DSMODPAK because its wav would not decode, and Schism DSSECRET because it is 2.8 s.

Walpurgis has no short reward cues: its sound folder is Hexen sound effects and voice lines.

Likely favourites by name and length: 14, 13, 07, 04, 03.

## Method notes

Daggerfall clips were cut from DAGGER.SND with a small Python script. Doom lumps were converted from the Doom sound format to wav. Ogg files were decoded with FMOD through the `fmod_toolkit` Python package already installed. Scripts are in the session scratchpad, not in the repo.
