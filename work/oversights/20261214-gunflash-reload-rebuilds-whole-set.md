# A reload rebuilds the whole tinted gun picture set

Priority: medium
Feature: Gun materials
From: queue/gunflash/done/02.opus.audit-and-simple-speedups.md

In `UZDoom/src/dd_tint.cpp`, `SetFor` and `FlashFrame` key picture sets by (gun, material, ammo), so a reload that changes ammo builds a whole new set. It re-reads every source picture on the game thread (Storm Uzi about 110 ms) and, for a metal gun, re-tints every normal frame (about 160 ms), though only the firing frames change. This is now most of a reload's time and could cause a visible hitch. The gunflash 03 card may cover it: it names the metal and wood masks and the barrel alignment, but not the per-frame re-tint of the whole set. Confidence high: measured in run 20261214-000934 (report `work/agent-reports/triaged/20261214-000934-r1-gunflash.md`; its timing note is not in `work/notes`).
