# First visit to a city in a new season may stall on the loading hold

Priority: medium
Feature: unknown

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 57 of the old index, repeats: 0):

[20261127-215001-r1-weaponvalues] **A first visit to a city in a new season may stall on the loading hold** (could be a stuck hold after a season conversion that freezes the player, or only a conversion slower than 150 s): the first winter run of town 9183 logged 'loading: conversion holds the game' and maptime stayed at 71 for the whole 150 s while the T09183W.ddt winter cache was written; the rerun with the cache present worked. Evidence: review/weaponvalues-02/run/smith-uz.log, log-smith.txt. Confidence: low-medium.
