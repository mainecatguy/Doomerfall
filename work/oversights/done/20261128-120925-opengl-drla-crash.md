# UZDoom OpenGL backend crashes at startup with DRLA loaded

Priority: high
Feature: unknown
Closed: 2026-12-14, by 01.opus.start-with-drla.md in lane opengl
Summary: Verdict: game cannot start without Vulkan; needs a check.

- [20261128-120925] [oversight] UZDoom (this repo build, e.g. review/interior-danger/uzdoom/uzdoom.exe at b5dcb890) crashes at startup on the OpenGL backend (vid_preferbackend=0) when the DRLA set (DoomRL_Arsenal_1.1.5, DoomRL_Monsters_Beta_7.3, drlax_1.2b) is loaded: C0000005 write to 0x20, same offset ...95E3, Not in a level. Stock DOOM.WAD E1M1 on OpenGL runs fine. Evidence: review/interior-danger/run/h2/CrashReport.zip and a repro run on E1M1 + DRLA (2026-11-28 12:14). Impact: any player or test machine without working Vulkan cannot play Doomerfall or DRLA at all, and Vulkan-less private desktops have no fallback. Unknown whether stock UZDoom 5.0.3 has the same bug or whether a vendored change caused it. Confidence: high that it reproduces, unknown cause.


---
Triage 2026-12-03: severity medium. Verdict: backlog (unverified).
