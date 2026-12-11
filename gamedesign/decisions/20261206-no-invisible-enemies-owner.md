# No invisible enemies (owner, 2026-12-06)

**Owner decided** [encounters][monsters]

The owner, 2026-12-06, after invisible "sergeants" in a Privateer's Hold-area dungeon (save "invisible enemies",
DDSHD732): "Going forward I would like to have a ticket to remove invisible enemies. I just think they make the game
appear to be buggy and I'm tired of supporting them."

What was seen: the invisible enemies were DRLA's `RLStealthChaingunguy` (stealth Former Commando, which looks like a
sergeant). DRLA's `RLStealth*` family carries Doom's STEALTH flag: invisible until it attacks or is hurt, then it fades
out again. Six of the seven in the save were at alpha 0. `mods/doomerfall/src/doomerfall_encounters.txt` keeps them on
purpose (line 167, `tier RLStealth* Standard`, and the `VampireHaunt` theme uses `classes=RLStealth*`).

## Rule

Monsters that are invisible or nearly invisible never spawn in Doomerfall: the `RLStealth*` family, ZDoom's `Stealth*`
monsters (already excluded), and any other monster that cloaks to near-zero visibility.

Not decided: partly visible shimmering monsters such as the Spectre's fuzz effect. They stay until the owner says
otherwise.
