# Doom net command stream misparse after long frozen save

Priority: high
Feature: Two games, one world
Summary: Verdict: needs a fix card.

Source: 20261212-092935-r1-levelup, r2-levelup.

What: I_Error 'Unknown net command' at d_net.cpp:3177, in 3 of 16 runs, after a long frozen save. Root cause not identified; a fix needs a reproduction series around pauseext and BACKUPTICS in d_net.cpp.

Could break: Doom crashes during play or after a save/load.

Confidence: medium-high.
