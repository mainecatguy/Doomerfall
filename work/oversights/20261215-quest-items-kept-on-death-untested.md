# Keeping quest items on death never tested in game

Priority: medium
Feature: Death
From: queue/extraction/done/01.opus.playtest-mode.md

DoomerfallExtraction.Wake (daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallExtraction.cs) keeps items with DaggerfallUnityItem.IsQuestItem. The -dfsynctest character has no quest items, so every run logged '0 quest items kept'. It may not work for a real quest item, which could lose quest items on death. On the play-test list: take a quest that gives an item, then die. Confidence the code is right: medium-high. Never run. Source: 20261215-172803-r1-extraction.
