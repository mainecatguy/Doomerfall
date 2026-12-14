# What the gun memory fix leaves in memory

Priority: low
Feature: Gun materials
From: 00.opus.gun-memory (notes/20261214-115605.md, audit "Left")

Memory is limited and no longer grows without end, but four parts of it are not under one limit (`UZDoom/src/dd_tint.cpp`):
- The metal analysis is kept per gun until a separate 256 MB limit (`PrepCap`); the Storm Uzi's is about 90 MB.
- The contents of a gun's two cache files (`flashFiles`, `GunPrep::file`) stay for every gun used in the session: 0.7 MB for the Widowmaker, 6 MB for the Storm Uzi.
- A firing picture still goes to the graphics card as a whole 640x480 texture (about 1.6 MB) when first shown.
- The Shredder Shotgun's first draw is about 7% slower than before (148 to 159 ms, once per gun); its reload is unchanged.

From the code and the run's measurements. Confidence: high.
