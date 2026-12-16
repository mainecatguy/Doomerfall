# Doom net command stream misparse after long frozen save

Priority: high
Feature: Two games, one world
Closed: 2026-12-14, Repeat of a crash fixed on 2026-11-28 (8c1f95d1, work/notes/20261128-093130.md): same 3 of 16 runs; cause found, 30 of 30 runs passed
Summary: Verdict: needs a fix card.

Source: 20261212-092935-r1-levelup, r2-levelup.

What: I_Error 'Unknown net command' at d_net.cpp:3177, in 3 of 16 runs, after a long frozen save. Root cause not identified; a fix needs a reproduction series around pauseext and BACKUPTICS in d_net.cpp.

Could break: Doom crashes during play or after a save/load.

Confidence: medium-high.
