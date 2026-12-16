# Fast travel does not pause Daggerfall during town conversion

Priority: medium
Feature: Fast travel
Closed: 2026-12-14, Fixed: DD_LoadingHold for fast travel in dd_treadmill.cpp, pausesync 01.
Summary: Verdict: needs a fix card.

Fast travel does not pause Daggerfall while Doom converts the destination town. Doom freezes its main thread in BeginTravel (DDTownCache::GetBlocking, dd_treadmill.cpp:2060) without first publishing its loading state. Doors and dungeon conversions defer the freeze a frame behind a loading hold; fast travel does not, so DoomerfallLoadingPause never pauses Daggerfall. Evidence: in paired runs Doom sent no state for 20-45 s after travel and Daggerfall never logged loading: Daggerfall paused. Could break: Daggerfall time, poison or disease ticks and quest timers advance while the player cannot act. Confidence: medium-high. Source: 20261212-130927-r1-fasttravel.
