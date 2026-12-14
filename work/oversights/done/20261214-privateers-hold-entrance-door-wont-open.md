# Privateer's Hold entrance-room door does not open to Use

Priority: high
Feature: Doors
From: 02.opus.find-and-reach-things.md
Closed: 2026-12-14, The test bot's fault, not the game's: it stood inside the door's swing, and doors wait for a player's body by design. From outside the swing one Use opens it (questbotb 02, second run).

In Privateer's Hold (exact-shape conversion, built with scripts/play/install.py), the door out of the entrance room, near Doom (790, 765, z 1152), walk-graph door nodes 7097/7099/7262/7265, does not open to Use. The QA bot's Use and the console +use/-use both fail from 25 to 45 units away while facing it. The prompt says Door and it stays shut (screenshots in review\questbotb-session\qa\shots). No dfdoor_ask, lock or lockpick line in uz.log, console log or df.log. With it blocked only 577 of about 10,000 walk nodes are reachable. Suspects: DFDoorBlocker.Used / DFDoor.TryUse in tools/dungeon_converter/door_objects.zs (floor check, or Use never reaching the blocker), or a lock whose ask is not logged. Confidence it affects players: medium-low. A December 4 run on the older grid conversion opened doors with Use. Source: 20261213-233521-r1-questbotb.
