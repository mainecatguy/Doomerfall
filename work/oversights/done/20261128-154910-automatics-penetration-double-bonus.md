Priority: unknown
Feature: unknown
Closed: 2026-12-14, Fixed: DMG_DD_DEALT in DoomerfallAutomatics.zs.

- [20261128-154910] [oversight] Automatics penetration likely applies some damage bonuses twice. DoomerfallAutomatics.Penetrate (mods/doomerfall/src/zscript/DoomerfallAutomatics.zs) deals the carried damage, which already includes them, with DMG_THRUSTLESS | DMG_NO_ENHANCE but without DMG_DD_DEALT. UZDoom/src/playsim/p_interaction.cpp (about lines 1236-1245) still applies source DamageMultiply and DD_BridgeDamageBonus unless DMG_DD_DEALT is set; DMG_NO_ENHANCE only skips inventory modifiers. Pistols' carry-through sets DMG_DD_DEALT. This could make penetrated enemies take more (or less, with a negative Daggerfall bonus) damage than intended. Found by reading code, not tested. Confidence: medium-high.
