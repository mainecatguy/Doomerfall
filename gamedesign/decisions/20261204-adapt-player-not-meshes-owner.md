# 2026-12-04: Never change the meshes; adapt player collision to Daggerfall maps

**Verdict: Owner decided.**

Raised by `dungeonshape` 04: at 777 sample spots a ramp under a low ceiling stops Doom's player where Daggerfall's
fits. Doom checks headroom from the highest floor point under the square body; Daggerfall checks from the point under
the body's centre.

Owner's words: "Do not compromise the fidelity of the converter, instead change player collision if we have no
choice." "We cannot ever compromise the meshes themselves, we adapt the character shape to fit them, that's a road to
hell." "Our modified collision rules should only apply when daggerfall maps are loaded."

- The converter keeps Daggerfall's geometry exactly. No floor, ceiling or wall moves to make the player fit.
- Where Doom's player collision differs from Daggerfall's, change player collision, and only on Daggerfall maps.
  Standard WADs keep Doom's rules.
- The player's already narrowed width applies to collision only.
