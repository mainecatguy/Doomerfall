## 2026-12-03: Skills for the unclear DRLA guns [weapons][skills]

Question (`work/questions/20261203-unclear-drla-gun-skills.md`, research `work/notes/20261128-060249.md`): approve
the suggested skills? Lightweaver: Energy Weapons. Nano-shrapnel Plasma Shotgun: Energy Weapons + Shotguns. Duke 2
Rifle (Rigelatin Assault Weapon): Energy Weapons (no skill today). Mother-in-Law: Explosives (no skill today). Shredder
Pistol: Pistols + Shotguns (today Pistols only).

- **Verdict:** Follows clearly (Lightweaver, Nano-shrapnel Plasma Shotgun, Mother-in-Law, Shredder Pistol); Leans
  (Duke 2 Rifle).
- **Answer:** Lightweaver: Energy Weapons. Nano-shrapnel Plasma Shotgun: Energy Weapons + Shotguns, using the higher.
  Mother-in-Law: Explosives. Shredder Pistol: Pistols + Shotguns, using the higher. Duke 2 Rifle: probably Energy
  Weapons. The owner confirms that one.
- **Rests on:**
  - Owner, items 19 and 21 ([decision](20261127-menus-gunskills-owner.md)): "research the four unclear DRLA guns first
    ... The Shredder Pistol is a Shotgun if DRLA's Renegade abilities affect it, a Pistol if the Scout multiplier does,
    both if both." The research found the Scout multiplier (`RLSharpshooterPerk`) on every fire path, and the Renegade
    free shell shot (`RLRenegadeExtraShot`) refilling the clip. Both apply, so both skills.
  - Owner, two-skill rule (2026-11-26): "A weapon that is both a Shotgun or Pistol and an Energy Weapon uses whichever
    skill is higher, never both at once." The Nano Plasma Shotgun fires plasma balls in a spread, DRLA marks it a
    shotgun, and the Renegade gets extra balls. It is both.
  - Owner's starting-gun mapping ([decision](20261126-light-carbine-starting-gun.md)): "Explosives the rocket
    launcher". The Mother-in-Law is a rocket launcher with an exploding fire-type rocket. Recharging its own rocket does
    not make it an energy gun.
  - Lightweaver: a self-recharging plasma beam that uses no ammo. It fits the merged Energy Weapons scope ("energy guns
    that recharge instead of using cells", `manual.md`). No other skill fits: it is not ballistic (Rifles, owner
    [2026-11-26](20261126-rifles-skill.md)), not a pistol, shotgun or launcher, and fires single shots.
  - AGENTS.md: "given a drop table's tier and weapon-type rules, Claude can choose the individual weapon mappings."
  - Duke 2 Rifle: uses no ammo, DRLA calls it an energy weapon, and has its own damage type. Rifles is ruled out (q05,
    [decision](20261127-triage-q05-unclear-drla-guns.md)), and its rocket mode has no explosion.
- **Challenge:**
  - Shredder: "Renegade abilities" could mean only the Renegade's shotgun perk (Shellshock, +50% pellets), which does
    not reach the Shredder. But the owner said abilities in general, and the free shell shot is a Renegade ability that
    does affect it. Kept.
  - Lightweaver and Duke 2 sit oddly with Energy's theme ("logistically expensive guns, carried by expensive cells"),
    since neither uses cells. For the Lightweaver, the merged scope already includes recharging energy guns, and nothing
    else fits. The Duke 2 does not recharge. It has unlimited normal shots, laser and rocket modes, and an automatic
    flamethrower mode, so it fits less cleanly. "No skill" is not struck by any quote, so it stays Leans.
  - Minor? No. Which skill a gun trains and boosts is visible to the player.
  - Deferred? No. These are per-gun tags in `DoomerfallWeaponCategory.zs`. The Shredder needs a new Pistol + Shotgun
    pair, but that is the owner's own rule applied, and the higher-skill pairing already exists.
- **Topic-file check:** the Shredder rule and the two-skill rule are in decision files and
  `work/backlog/skills-in-doom.md`, not a `gamedesign/` topic file. Flagged.
