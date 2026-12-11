# Magic 06 follow-ups: crowd spells (sent to the PO for grooming, owner 2026-12-06)

Magic 06 (crowd-control spells on enemies) is merged in batch 39 (integration 38505dad). The owner reviewed the run's
own choices on 2026-12-06 and sent these to the PO. Branch and notes: `agent/night-20261206-014542`,
`work/notes/20261206-014542.md` and `work/notes/20261206-023943.md`.

## 1. Spells hit monsters behind walls (high priority)

Owner: "Spells hit monsters behind walls. What? Do AOEs and splash effects go through walls in Daggerfall? ... send this
to PO for grooming", high priority.

- Today: a crowd spell picks the nearest X monsters by 3D distance from its centre, with no line-of-sight check.
- Daggerfall Unity: area spells use `Physics.OverlapSphereNonAlloc` with no raycast (`DaggerfallMissile.cs`
  `DoAreaOfEffect`, about line 481), so in Daggerfall they also reach through walls.
- Doom: splash damage (`A_Explode` / radius attacks) checks sight, so walls block it.
- **Answered (owner, 2026-12-06): "Doom rules."** A crowd spell needs line of sight from its centre. Decision:
  `gamedesign/decisions/20261206-crowd-spells-walls-and-choices-owner.md`. Carded and approved (owner, 2026-12-09): `magic` 08 (touch spells) then `magic` 09 (walls).

## 2. Spell effects on monsters live in Doom's saved state

Owner: "It should be saved in the zdoom tactical state with the monster states. It should be a doom monster state now.
We need to do this. Send to PO for refinement."

- The owner said this in reply to the manager's line "Any spell without the crowd-spell marker gets reset on load".
  The manager read it as: a crowd effect on a monster (paralyzed, silenced, pacified, charmed, and its time left) is
  Doom monster state, saved with Doom's tactical state like any other monster state. That reading is the manager's;
  confirm with the owner what he meant before carding.
- **Confirmed (owner, 2026-12-09):** "yes" to that reading.
- To check first: whether active effects already survive a save and load. The notes don't say.
- Separate thing the owner was reacting to: the `Tag = "doomerfall-crowd-1"` marker is on spells in the player's
  spellbook, not on monsters. It tells new spellmaker spells apart from old saves' spells, which are converted to
  standard settings on load. The run's reviewer flagged that a spell without the marker (a cleared Tag or a mod-made
  spell) is overwritten on every load. **Owner, 2026-12-06: the marker is "Fine."** No change to it.

## 3. Fractional magicka must be saved

Owner: "Leftover fractional magicka isn't saved ... it should be."

- Today: `DoomerfallCrowdSpells.cs` keeps the fraction spent past whole magicka in a static `debt` field. It resets on
  load and is not in the save, so save and quit loses under 1 magicka. Daggerfall owns magicka, so the fraction belongs
  in Daggerfall's save.
- **Priority: low (owner, 2026-12-09).** Carded as `work/queue/magic/07.sonnet.fractional-magicka-saved.md`.
