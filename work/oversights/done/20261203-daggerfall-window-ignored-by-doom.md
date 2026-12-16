# Daggerfall-opened windows or house-entry popups can freeze play behind an invisible window

Priority: high
Feature: unknown
Closed: 2026-12-14, Fixed: HandleUiAsk in dd_bridge.cpp, work/notes/20261204-033752.md.

Severity: high. Verdict: needs a fix card (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 157 of the old index, repeats: 2):

[20261201-161356-r1-questsbasic] Doom may ignore Daggerfall's request to show a window Daggerfall opened by itself: after Use on a guild quest giver Daggerfall asked Doom 36 times to show DaggerfallGuildServicePopupWindow and Doom logged nothing (HandleUiAsk in UZDoom/src/dd_bridge.cpp returns silently when busy or UiCanOpen fails). Could leave Daggerfall paused behind an invisible window at a guild turn-in. Confidence medium-low (test teleports and scripted Use; an earlier harness did show a message box). Evidence review/quest-foes/run/f7-df.log.
