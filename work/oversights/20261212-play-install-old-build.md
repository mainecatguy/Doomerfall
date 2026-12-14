# Owner play install does not start a console save

Priority: medium
Feature: Play installer and launcher
Summary: Verdict: unverified.

What is wrong: the owner play install (D:\dev\DoomDaggerfall-loop\play) does not start a synchronized save from the console save command; integration b5b9b7c1 does.

Evidence: review\test-saves\work-play\s000-p01: QA reply was console ok, uz.log has no save N: line. All 55 Gun Test saves timed out there but passed 55 of 55 on integration (reports 20261212-105217-r1/r2-testsaves).

Could break: any tool that saves through the console fails on the play install; Gun Test saves are not in play\run\saves.

Confidence: medium on cause (probably an older build), high on the failure.
