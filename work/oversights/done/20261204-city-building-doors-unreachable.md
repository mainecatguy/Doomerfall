# 44 building doors reported unreachable in a Daggerfall-region city

Priority: medium
Feature: unknown
Closed: 2026-12-14, by 01.opus.unreachable-building-doors.md in lane citydoors
Summary: Verdict: may be a fault in the check; unverified.

Source: `20261204-053642-r3-mapshape` (card `02.opus.wire-exact-exteriors.md`). Unverified.

**What is wrong:** `tools/dungeon_converter/exterior_doors.py` reports 44 of 872 building doors unreachable on Daggerfall-region city group 9183 (for example door9, door15, door98).

**Evidence:** the same 44 are reported on both the grid and exact maps. Not investigated.

**Could break:** either 44 doors there cannot be reached or used in the shipped game, or the check is wrong for them.

**Confidence:** medium that something real is behind it.
