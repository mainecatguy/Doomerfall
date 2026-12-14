# Doom guard bots occupy player slots and set off Daggerfall action records

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 141 of the old index, repeats: 0):

[20261128-143559-r1-passiveguards, 20261128-143559-r2-passiveguards] Doom guard bots occupy player slots and so set off Daggerfall action records that only the player should trigger (only DoorText was fixed), so provoked or monster-fighting guards could set off levers, traps, teleporters and moving walls, opening routes or hurting and moving things. Evidence: tools/dungeon_converter/action_objects.zs DFActionHandler.WorldTick runs Use, Attack and walk-into/walk-on triggers for every player slot; a paired run showed DoorText records firing with nobody at the door. Confidence: high from the code; effect on non-DoorText records not tested.
