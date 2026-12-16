# Unity build state file committed by mistake

Priority: medium
Feature: unknown
From: queue/extraction/done/01.opus.playtest-mode.md

Commit ed817e93 on the playtest-mode branch changed daggerfall-unity-master/Assets/AddressableAssetsData/Windows/addressables_content_state.bin (same size, different bytes, a Unity build side effect). It should be restored from a3c22917~1 before merging; runs r1-r6 were refused permission to do it with git checkout or git restore. Could pollute the merge with a build artifact. Confidence: high. Reported in 20261215-164314 r1 to r6.
