# Monster hits on the player may skip passive ModifyDamage

Priority: medium
Feature: unknown
Summary: Verdict: unverified.

Source: 20261212-101516-r2-oversightfix.

What: A test-only ModifyDamage counter on the god-mode player (tools/quest_shield/quest_shield.zs, QSHitCounter) counted 0 hits from a quest foe that was in attack states for 130-156 tics at 66-200 units. Either every shot missed, or monster hits on the player skip the player's passive inventory modifiers (p_interaction.cpp GetModifiedDamage, about line 1250). Not investigated.

Could break: player-side damage items such as armor or perks relying on passive ModifyDamage may not apply to monster hits.

Confidence: low.
