# Death desync: Daggerfall alive while Doom is dead

Priority: medium
Feature: Death
Summary: Verdict: unverified.

Source: 20261212-092935-r2-levelup.

What: After Daggerfall's death, a Daggerfall-side heal (regeneration effect or a potion used through a window) can raise HP above 0. DoomerfallHp.Fill then clears its dead flag, while Doom stays dead on its death screen. Daggerfall runs alive in the background until a load.

Evidence: DoomerfallHp.cs lines 75-76 (deadLatched clears whenever HP > 0) and the PST_DEAD death hold in dd_bridge.cpp.

Could break: the two games disagree on whether the player is alive (death and time state). A fix would keep Daggerfall's player dead once dead, which changes Daggerfall's rules (owner call).

Confidence: medium that it can happen, low that the player notices.
