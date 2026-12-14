# New Game start fails under machine load

Priority: high
Feature: New game and character creation
From: queue/questshield/done/01.opus.protection-after-returning.md

dd_bridge.cpp:578 (ngDeadline) gives the whole New Game start 20 s from character creation. In review/quest-shield-paired, log-fresh1.txt shows fast travel released after 25722.3 ms, then 'new game: FAILED, the start location did not load'. log-fresh7.txt and log-returnfix2.txt show the same with 9 to 26 s fast travel; unloaded runs of the same build take under 1 s. On a slow or busy PC a New Game can fail with 'Could not start the game', and paired tests fail at random. Line 2573 extends the deadline only while a loading hold is active, which these failures suggest does not cover the arrival afterwards. Confidence: medium (pattern seen, timing not traced further). Source: 20261214-114038-r1-questshield.
