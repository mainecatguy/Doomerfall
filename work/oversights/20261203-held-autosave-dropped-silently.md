# Held and map-change autosaves can be dropped without telling the player

Priority: medium
Feature: unknown

Severity: medium. Verdict: unverified.

What is wrong: [20261203-231855-r1-bugfix] Doom's held autosave is dropped after 60 s with only a log line, and the map-change autosave is also dropped silently for reasons other than quest moves (an open window, a Daggerfall phase).

Evidence: DD_BridgeAutosaveHold in dd_bridge.cpp; log line "save: dropped a held autosave".

What it could break: saves. Both go against "never drop a save without telling the player".

Confidence: high, from reading the code (as reported). Card 05.opus.quest-teleport-hold.md.
