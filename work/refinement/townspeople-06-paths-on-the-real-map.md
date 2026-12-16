# Townspeople find their way on the real map

Priority: medium
Feature: Townspeople

Draft, not approved. Priority: medium (proposed). Model: opus. Lane: `townspeople` 06, after 05.

Townspeople plan their walks on Daggerfall's automap, which doesn't match the town you walk in: gates are sealed and some props
count as open ground. Plan walks on the real converted town instead, and make the search fast enough not to cause hitches. The
research covers how and what can go wrong: `work/notes/20261210-townspeople-research.md`, section 1 and cards 6 and 7.

The owner's request, as recorded 2026-12-10 (a summary, not a quote):
townspeople need to pathfind on the real sector geometry, but it must be efficient.

Owner's words (2026-12-14): "The question is do we still need this because this originally came up because of the graveyard movement being bugged which mutated into its
own mess. I don't know that we really need this. Investigate and let me know either way."

**What the investigation found (2026-12-14): probably not needed.** Waiting for the owner to drop it or keep it.
- The graveyard bug is fixed. After `townspeople` 05, a two-day check of Gothway Garden and the City of Daggerfall had nobody without a path and nobody jumping.
- People still clip things a little. An estimate made without running the game: about a third or more of trips brush a wall corner, and about 3 in 100 clearly cut through something.
- People don't use Gothway Garden's cemetery gates, but nobody is sent there now.
- Slowdowns were never measured. The searches run in Daggerfall, so they shouldn't freeze the picture.
- A much smaller fix, a stricter check when paths are straightened, would stop most of the corner brushing. It wouldn't fix the worst few spots or some doorways.
- Only those two towns were checked.

Done when:
- A two-day check of the City of Daggerfall shows no walk through something solid in Doom's map, and people walk through Gothway
  Garden's cemetery gates.
- No search takes more than 2 ms of a frame in live play, with times before and after in the notes.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
