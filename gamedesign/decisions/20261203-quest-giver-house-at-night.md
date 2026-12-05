## 2026-12-03: Quest giver's house at night [quests][npcs]

Question (`work/questions/20261203-nobody-home-at-night.md`): at night Daggerfall disables the people of a closed
house, quest givers included. A quest building stays unlocked (`PlayerActivate.BuildingIsUnlocked`, "Buildings part of
an active quest are always unlocked"), so the player walks in and finds nobody, with no hint. Should it stay as in
Daggerfall, or get a message such as "Nobody is home; come back during the day"?

- **Verdict:** Leans.
- **Answer:** Probably neither option as worded. The quest giver should be at home at night, standing there, so no
  hint is needed. If the owner prefers Daggerfall's empty house, a short message is the cheap fallback.
- **Rests on:**
  - Owner, 2026-11-27 (`decisions/20261127-townspeople-owner.md`, sheet item 88): "People go home at night and stand
    there."
  - `gamedesign.md`, "In-engine object permanence": things "don't disappear, pop out of existence".
  - Earlier entries `20261124-standing-sleepers.md` and its recheck: hiding people at night is ruled out for the same
    reason.
  - Daggerfall Unity hides them in `DaggerfallInterior.cs` (people in closed buildings `SetActive(false)`).
  - Inference: a resident who is in the house by day and missing at night has disappeared from their own home. That is
    what the owner's rule and the permanence principle rule out.
- **Challenge:**
  - Sheet item 88 was about townspeople (and probably the sleeper pose). Its original text is no longer at hand, and it
    may not have been meant for a house's own static NPCs, quest givers included. My standard rules say not to strike
    an option on general owner wording that plainly wasn't about this case.
  - Having the quest giver at home at night is also something the player can see. They could talk and take quests at
    night, which Daggerfall never allowed.
  - So this cannot be Follows clearly. Downgraded from a first reading of Follows clearly to Leans.
  - It is not Deferred: no new system, just not hiding NPCs that already exist.
  - One-line confirm for the owner: "Your rule 'people go home at night and stand there': does it cover house residents
    such as quest givers, so they stay visible at home at night (and no hint is needed)?"
