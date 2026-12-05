# 2026-12-04: Fast travel rolls encounters; world encounters are F(location, game time)

**Verdict: Owner decided.**

- Fast travel rolls encounters that can interrupt it, as in Daggerfall.
- Random encounters in the world use Doomerfall's own separate system: a function of (location in the world, game time),
  "so we're not having to serialize this crap". Untouched packs are not stored.

**Deferred (owner, 2026-12-04):** fast travel interruptions are a post-release item (`work/future-ideas.md`), not built for the initial release.
