# 2026-12-03: Townspeople walking: approve the proposal and first card?

Source: `work/questions/20261203-townspeople-walking-proposal.md` (npcwander r1-r6, batch17). Proposal:
`work/notes/20261128-054504.md`. Follows [the townspeople decision](20261127-townspeople-owner.md).

**Verdict: Deferred** for (1). **Leans** "later" for (2). (3) is answered by the owner's later decision. Kept after
challenge.

**Answer.**
1. Approving the direction and the first card is the owner's call. It is a consequential architecture choice: which
   engine owns walkers, the trip messages, and what Doom reports back. The owner asked for research first so he could
   review it, and only the owner moves work to todo. Settled parts that need not be asked again: the proposal matches
   the owner's stated direction ("Daggerfall handing its schedule to Doom"; people "walk around town and go in and out
   of buildings"). Real street doors with no popping follow from object permanence.
2. Probably later. The owner's walking rule says nothing about reacting to combat, and fleeing or crowd behavior would
   be new behavior beyond Daggerfall's schedules. The simplest approach is to keep the first card to walking.
3. No need to ask. Whatever the earlier "NPCs don't actually move around" remark meant, the owner's 2026-11-27 decision
   states what he wants: people walk around town and use buildings by day, and go home at night and stand there.

**Rests on.**
- Owner 2026-11-27: "townspeople should walk around town and go in and out of buildings, with Daggerfall handing its
  schedule to Doom; first a research and architecture task"; "People go home at night and stand there."
- `gamedesign.md` object permanence: things "don't disappear, pop out of existence, or appear from nowhere."
- AGENTS.md: "Only the owner approves moving an item from backlog to todo."

**Challenge.**
- *Could (1) be Follows clearly, since it matches his words?* The direction does. But the message split and
  "detached" reporting are architecture he reserved by asking for research first. It stays Deferred.
- *(2) and systemic cause and effect:* the immersive-sim principle favors reactions eventually. That supports "later",
  not "never", and it does not force them into the first card. Leans.
- *(3):* dropping the clarification would be wrong if the answer changed the first card. It does not, because the
  first card follows the 2026-11-27 rule either way.

**Flag.** The 2026-11-27 townspeople rule is in no topic file (no npcs topic file exists).

**Unsure.** Whether the owner wants crowd reactions bundled in, for the immersive-sim feel.
