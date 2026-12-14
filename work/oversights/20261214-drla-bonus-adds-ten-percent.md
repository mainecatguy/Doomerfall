# DRLA damage bonus adds about 10% extra at +100%

Priority: medium
Feature: Damage numbers and damage types
From: queue/projectiletag/done/02.opus.damage-from-the-tag.md

On DOOM.WAD E1M1 with DRLA, bridge/test/damage_bonus_test.py --drla fails 2 of 9 checks. At +100% bonus (10000 bp), a 10-damage hit on a Cyberdemon takes 22 instead of 20, direct and hitscan. +50% is right (15). Older build uzdoom-merge-ammo fails the same way, so not from this change. Something under DRLA may add about 10% at high bonuses, or the test expectation is out of date. Not investigated. Medium confidence it is a real damage difference. Source: 20261214-002943-r1-projectiletag.
