# 2026-12-04: Outdoor packs belong to places; untouched packs never expire; corpses decay after 3 game days

**Verdict: Owner decided.** Answers to the three questions from `bugfix` 05b (run 20261204-192912).

- **Packs belong to places.** Keep the current encounter rate (a running player meets many more packs than in
  Daggerfall) for now; the owner will play-test it.
- **Untouched packs must not expire with time.** The owner called a 2.4-4.8 game hour life for untouched packs a
  category mistake and a design flaw: "packs generally should be fixed truths". The owner did not approve that design.
- **Corpses decay** (new; replaces "corpses never decay", 2026-11-27): a corpse gets a timestamp, and when its data is
  read and the timestamp is more than 3 game days old, the corpse is dropped. This applies to every corpse that can
  decay. Enemies that do not look like they would decay (for example, completely made of metal) last forever. Possibly
  a per-type expiration time.
  **Replaced 2026-12-10:** every corpse decays; there are no never-decay types (owner, 2026-12-10: "changed my mind, everything decays" ([details](20261210-ui-encounter-batch-owner.md))).
- **Fast travel** works like Daggerfall's: if fast travel can be interrupted by an encounter in Daggerfall, it can be
  interrupted here in the same way. Fast travel encounters are not implemented yet.
