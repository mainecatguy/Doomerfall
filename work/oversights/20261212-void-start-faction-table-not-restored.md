# A Void start (no character) does not restore the faction table on load, so two loads of one save differ

Priority: medium
Feature: unknown
Summary: Verdict: unverified.

In a game started without a character (the Void start), loading a save did not restore the faction table: two loads of one save gave different faction states in the world seeds audit (tools/world_seeds, earlier build). Unknown whether a normal game save and load is affected. If so, faction power and rulers could change across a reload. Source: 20261212-150803-r1-seeds. Confidence: low; may only apply to the Void start.
