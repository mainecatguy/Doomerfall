# Saved gun pictures: builds on one PC delete each other's, and the 30-day cleanup can drop used ones

Priority: medium-low
Feature: Gun materials
From: notes/20261214-131425.md

Two leftovers of the gun cache fixes (guncache 01), found in the Manager's review of `UZDoom/src/dd_tint.cpp`. Neither shows a wrong picture; both only make
the first equip of a gun slow again.

- **Builds delete each other's data.** The default folder (`M_GetCachePath` + `doomerfall-tint`, set in `Start`) is the same for every build on the PC, and
  `CleanCacheDir` deletes every gun's file made by different gun drawing code as soon as a build starts drawing guns. On the owner's PC a test or lane build
  that doesn't pass `-ddtintcache` (`tools/qa/qa.py` doesn't) wipes the play folder's saved pictures. Before, only the guns that build drew were replaced.
  Players with one build are not affected.
- **The last-used day isn't always saved.** `FileCache::Get` updates an entry's day only in memory and doesn't mark the file to be saved, so the day reaches
  the disk only when something new is added. A picture used every day for over a month can then look unused, and be left out at the next save.

Confidence: high on both, from reading the code; not run.
