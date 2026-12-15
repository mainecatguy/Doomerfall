# A rebuilt dungeon map refuses every Doom save made in it (map MD5 changed; taken-item indexes may shift)

Priority: high
Feature: Saving and loading
Closed: 2026-12-14, by 01.opus.load-daggerfall-save-alone.md in lane savefallback
Summary: Verdict: breaks in-dungeon saves across updates once the town-cache version key lands; backlog.

Converter changes and saved dungeons (from 20261212-122335-r1-supplycrates). A Doom save stores the map MD5 (UZDoom p_saveg.cpp:918-930), and a taken map item is saved as its index in the map item order (dd_treadmill.cpp AssignMapItemIds). When any converter change rebuilds a dungeon a player has a save in (new install prebuilt Privateers Hold, or a cleared or versioned town cache), that save is refused with Savegame is from a different level. The Daggerfall place record taken-item marks can also point at the wrong items. Evidence: D:\dev\DoomDaggerfall-loop\review\supplycrates-removed\play\run-checks\oldsave-after\log-console.txt lines 4169-4171. Could break every in-dungeon save across an update once the town-cache version key (backlog) starts rebuilding maps. Related: oversights/20261203-town-cache-no-converter-version.md. Confidence: high.
