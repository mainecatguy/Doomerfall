# Townsfolk Near takes the random generator by value, so places and patrol stops repeat

Priority: medium
Feature: unknown
Closed: 2026-12-14, by 05.opus.real-homes-and-places.md in lane townspeople
Summary: Verdict: needs a fix card.

Townsfolk.cs Near takes the random generator by value, so every Near call in one persons setup draws the same candidates. Roamers get 2 distinct places instead of 3, guards patrol 2 stops instead of 4 (research note 20261210: 288 of 288 Roamers in the City of Daggerfall). Fix is one ref but changes every towns people. Reported by 20261212-111907-r2-townspeople (card 04.opus.hangouts-by-size). Could break townspeople variety and guard patrols. Confidence: high.
