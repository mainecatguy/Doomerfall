## 2026-12-03: Outdoor quest ambush packs after fast travel [quests][encounters]

Question (`work/questions/20261203-quest-packs-after-travel.md`): after fast travel, should an outdoor quest ambush pack
stay where it appeared, or come and find the player near the new position, like Daggerfall's "send foe" assassins?

- **Verdict:** Follows clearly.
- **Answer:** The pack stays where it appeared, frozen, until it is killed or the quest ends. To finish the quest the
  player goes back to that spot. Daggerfall's own `create foe` / `send foe` keeps its normal behaviour: if the quest still
  has waves left, Daggerfall sends new ones near the player by its usual rules (with no copies of the quest item, as the
  owner ruled 2026-12-01). The pack left behind is never moved.
- **Rests on:**
  - Owner, 2026-12-02 (`decisions/20261202-off-window-monsters-owner.md`): touched packs "stay frozen where they were (no
    off-screen simulation)".
  - The card the owner approved (`work/queue/outdoorpacks/done/02.opus.one-outdoor-monster-system.md`). It says quest
    packs are "recorded from the moment they spawn and kept until killed, so leaving by fast travel no longer strands
    the quest", and that monsters away from the player do not move.
  - `gamedesign.md`, "In-engine object permanence": things "don't disappear, pop out of existence, or appear from
    nowhere ... what moves goes somewhere the player could follow".
  - A pack that vanishes from one place and turns up near the player somewhere else breaks both rules.
- **Challenge:**
  - Isn't coming to find the player simply Daggerfall's behaviour? No. In Daggerfall Unity a wilderness foe is a loose
    streaming object (`CreateFoe.cs`, `TrackLooseObject`) that is lost when the player leaves. Daggerfall never moves it.
    New sends are new waves, and those are kept.
  - Rejecting `outdoorpacks` 02 changed only how packs are stored (owner, 2026-12-03), not this behaviour.
  - Is this a new system? No. It is the behaviour already built and approved.
  - Kept as Follows clearly. The rules it rests on are in decision files and the approved card. The off-window rule
    is not yet in a topic file (there is no encounters topic file). Flagged.
