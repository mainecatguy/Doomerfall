# A kill quest target can die in a Civil War fight and Daggerfall credits the kill

Priority: high
Feature: unknown
Closed: 2026-12-13, fixed: oversightfix 03, work/notes/20261212-101516.md
Summary: Verdict: quest completes without the player; unverified.

- [20261204-220300-r2-questsfull] [oversight] A kill quest's target can die without the player in a Civil War dungeon, and Daggerfall still credits the kill.

What is wrong: a Civil War fight appears able to kill a quest target, and the quest counts it.

Evidence: in `D:\dev\DoomDaggerfall-loop\review\quests-travel2\run\log-e1.txt` Druigod rolled `civilwar 1` (`DDWAR civil war: army A 427 ... army B 100`). `e1-df.log` shows many monster deaths within seconds of entry, then 21 s in `death a091b09a7338b000 ... leader, quest foe monster, kills 1` and the box "You have slain Gondyrick Mastersley.", although that test stage never asks for a kill.

Could break: kill quests may complete before the player reaches the target, or quest moments may be lost.

Confidence: medium that the war killed it; the cause was not investigated.
