# Player body: Daggerfall's against map geometry, Doom's against actors

Owner, 2026-12-04, answering `playercollision` 01.

"We want the player character to have collision as a daggerfall character."
"Collision only applies to the things this would break i.e. game geometry."

On Daggerfall maps the player collides with map geometry as Daggerfall's character does (round body, floor height from under its centre). Against monsters, projectiles and other actors the player keeps Doom's normal size. Standard WADs are unchanged.
