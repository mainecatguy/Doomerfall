# 2026-12-03: Hide enchantments that do nothing on guns?

Source: `work/questions/20261203-inert-gun-enchantments.md` (run 20261201-172523-r1-gunenchantments). Related:
[triage q02](20261127-triage-q02-language-enchantments.md), [batch 11](20261127-qa-batch11-owner.md).

**Verdict: Leans** (downgraded from Follows clearly in the challenge, under the standard rules).

**Answer.** Probably hide them for guns in the item maker until they work. This covers Potent Vs, Low Damage Vs, the
strike part of Vampiric Effect, and Cast When Strikes with a spell that does no damage. Each one returns once its
backlog work (`magic-strike-artifacts`, `magic-enemy-class-enchantments`) makes it work on guns.

**Rests on.**
- Owner, 2026-11-27 (batch 11, item 3): items and souls with dead language powers "get something else instead". The
  owner did not keep powers that do nothing on items.
- Owner, 2026-12-02: pre-release, cards need not keep old saves loading
  ([details](20261202-no-old-save-compat-owner.md)). So nothing is lost by hiding a power now and offering it later.
- Inference: Low Damage Vs is a drawback that gives free enchantment points but does nothing. That undoes the cost
  balance of Daggerfall's item maker, which the pillar gives to Daggerfall ("owns the game rules").

**Challenge.**
- *Stretched reading:* the language ruling was about powers that are dead for good, on existing items and souls. It
  was not about item maker offers or powers that are only waiting to be built. That is general owner wording that was
  not about this case, so it cannot strike "keep offered". Downgraded to Leans.
- *"Daggerfall's systems are all planned"* argues for going ahead with features before their dependencies. But it is
  about building things, not about selling a power that does nothing. It does not favor keeping them offered.
- *Split option:* hide only the exploit (Low Damage Vs) and keep the harmless ones with the "(no gun effect)" label.
  The player sees a difference, so it is a real alternative. Whatever the owner picks, Low Damage Vs's free points are
  the strongest reason to act.
- *Deferred?* No new system.

**Flag.** The language-enchantment ruling (batch 11) is in no topic file.

**Unsure.** Whether the owner prefers the "(no gun effect)" label as a promise of future features.
