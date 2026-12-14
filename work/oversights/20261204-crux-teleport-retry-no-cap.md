# Mantellan Crux quest teleport retries forever

Priority: unknown
Feature: unknown

From the reviewer of `bugfix` 07 (run 20261204-021647, verified), 2026-12-04.

**What is wrong:** the Mantellan Crux teleport retry has no cap or backoff (`DoomerfallQuestStandIns.cs:254-270`, `TeleportPc.cs:80-124`). If the move can never succeed, it retries about every 24 s (run cf2).

**What it could break:** the player sees a repeating hitch, is pulled away again and again, and the teleport autosave is rewritten each time. A failure after Doom's 180 s limit holds position sync the whole time. The hitch and autosave cost were not measured.

**Confidence:** high that it repeats forever; medium-low that the cost goes beyond the interruption.
