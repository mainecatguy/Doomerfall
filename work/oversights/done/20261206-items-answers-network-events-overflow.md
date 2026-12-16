# Item answers still sent as network events can overflow the net buffer

Priority: high
Feature: unknown
Closed: 2026-12-14, Fixed: commit c2fa3724.
Summary: Verdict: Doom can crash with many guns; needs a fix card.

What is wrong: dd_items.cpp still queues Daggerfall's item answers to the mod (dfg_state, dfg_drop, dfd_use, dfa_add, dfa_loaded, dfa_unload) as network events, drained by the never-refusing SendNetworkEvent loop, even while Doom is paused under Daggerfall's inventory window. One gun swap or drop sends about 5-20 lines.

Evidence: reports 20261205-233006-r1-bugfix and -r2-bugfix. On stock E1M1, netflood.py triggers the fatal 'Attempted to write past end of stream' with 300 old pile event strings (about 22 KB); 150 strings (about 11 KB) do not. Not reproduced for gun items.

Could break: crash while dropping or using many guns in one inventory session (about 150-200 lines, roughly 15 KB).

Confidence: moderate.
