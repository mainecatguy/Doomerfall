# Quest NPC faces may depend on play history via the quest UID

Priority: medium
Feature: Daggerfall quests
Summary: Verdict: unverified.

The quest UID (DaggerfallUnity.NextUID) counts up with play history. Face tests say quest faces are tied only by quest UID, so quest NPC faces may depend on play history (comments in DoomerfallFaceTest.cs:53 and DoomerfallHudShotsTest.cs:51). Could make a quest person face differ between two players at the same place and time. Confidence: medium, not investigated. Source 20261212-121915-r1-seeds.
