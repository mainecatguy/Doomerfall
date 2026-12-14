# Sounds added by AddSoundLump are not in the name hash, so saved ones come back silent

Priority: medium
Feature: unknown

Severity: medium. Verdict: needs a fix card (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 178 of the old index, repeats: 3):

[20261201-232108-r1-loopingaudio] Sounds added at runtime with SoundEngine::AddSoundLump are never added to the sound name hash, so FindSound by name cannot find them and a runtime Doomerfall sound (such as DAGGER.SND ddsnd clips) saved while playing may come back as a silent channel; only the weather loop was fixed, by keeping it out of saves. Evidence: UZDoom/src/common/audio/sound/s_sound.cpp:1548; tools/loopingaudio test on the old build, after.zds holds soundid empty on channel 77. Confidence: medium-high for the restore failure, low for whether any other system depends on name lookup.
