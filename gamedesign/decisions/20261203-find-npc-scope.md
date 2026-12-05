## 2026-12-03: Find NPC scope [ui][quests]

Question (`work/questions/20261203-find-npc-scope.md`): today Find NPC finds the NPCs that active quests name, wherever
they are, plus everyone in the current town (loaded NPCs, building residents, townspeople). The goal card said Find NPC
works only for NPCs the player has a quest reason to find. Should typed searches be narrowed to quest NPCs, or keep
quest NPCs plus the current town's people?

- **Verdict:** Leans.
- **Answer:** Probably narrow typed searches to quest NPCs only, as the goal stated. The owner should confirm, because
  the same goal also said to keep the existing behaviour and limits.
- **Rests on:**
  - The goal card, as quoted in `work/notes/20261128-121529.md`: "Find NPC only works for NPCs the player has a quest
    reason to find". The same goal said "keep the existing behaviour and limits", and the town search was part of those
    limits (built in `work/notes/20261127-211845.md`).
  - Inference: the explicit scope line is more specific than the general "keep existing", so it weighs more.
  - Daggerfall's own way to find townspeople is asking around in dialogue ("Where is ..."). Daggerfall's systems are
    all planned (`gamedesign.md`), and a town-wide finder would partly bypass them. That also points to quest-only, but
    it is common sense, not a settled fact.
- **Challenge:**
  - The two goal statements conflict. Neither is in `gamedesign.md`, a topic file or a decision file. The goal file
    is uncommitted and known only through a run note. So nothing here is a quotable settled fact strong enough to strike
    an option.
  - The options differ in what the player can find, which is player-visible, so this is not a minor detail.
  - No architecture ripple: it is a filter on an existing search. Not Deferred.
  - Kept as Leans, with low confidence. It goes to the owner.
