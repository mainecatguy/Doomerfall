# No game sound starts on the ammosounds lane's engine

Priority: critical
Feature: Ammo and ammo tiers
From: 05.opus.sounds.md
Closed: 2026-12-14, The demo's engine folder had no sndfile.dll, which decodes DRLA's sounds. With it, the same engine plays them and the sound test passes 296 of 296.

On the engine built from lane ammosounds (commits e3debd02 to f7be9029), no sound starts, even with DRLA only and no Doomerfall mod. tools/ammosounds/stock_sound.py logs 'playing 0 0 direct 0' where the 2026-11-28 engine (review\shotgun-knockback) logs 'playing 1 1 direct 1'. SoundEngine::StartSound (UZDoom/src/common/audio/sound/s_sound.cpp) sees isValidSoundId false. Cause is either this lane's change (new FISoundChannel/SoundRenderer fields, DD_Next handling in StartSound) or something merged into integration since 11-28; not told apart because no build of e3debd02~1 was possible. If on integration, the game has no sound. Logs: D:\dev\DoomDaggerfall-build\ammosounds-stock\old.out and new.out. Confidence sound fails on this engine: high; cause: unknown.
