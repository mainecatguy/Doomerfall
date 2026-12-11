# Daggerfall loading pause releases after 60 s

What is wrong: Daggerfall's bridge pause (DoomerfallLoadingPause) releases after 60 s without a Doom state. A genuine Doom load hold longer than 60 s makes Daggerfall resume its game clock and effects while Doom is still frozen.

Evidence: 120 s hold test log shows 'loading: Daggerfall released, resumed True' at +60 s (run 20261206-021439, card b3.sonnet.loading-pause-and-townspeople).

Could break: time, effects and saves desync between engines on slow loads.

Confidence: medium.
