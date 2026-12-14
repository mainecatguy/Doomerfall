# Play installer copies sound DLLs from a different build folder than the UZDoom it installs

Priority: medium
Feature: Play installer and launcher
From: queue/launcher/done/02.opus.behaves-like-uzdoom.md

scripts/play/install.py (SOUND_DLLS, main) copies sndfile.dll and soft_oal.dll from D:\dev\DoomDaggerfall-build\uzdoom-launcher\Release, not from the DoomDaggerfall-build\uzdoom\Release build it installs; that build has no DLLs (checked with ls). If the launcher folder is stale or missing, the install fails or Doom gets mismatched sound libraries. Confidence: high that the dependency exists, low that it is broken today.
