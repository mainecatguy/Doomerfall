# Hotkey unequip leaves a gun's held enchantments running

Priority: medium
Feature: unknown
Closed: 2026-12-14, by 01.opus.hotkey-armor-enchantment-stays-on.md in lane hotkeyarmor
Summary: Verdict: trivial fix; needs a fix card.

Severity: medium. Verdict: needs a fix card (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 74 of the old index, repeats: 1):

[20261128-005209-r1-enchantgunskills, 20261128-005209-r2-enchantgunskills] DoomerfallHotkeys.cs:559 unequips with ItemEquipTable.UnequipItem(item), which in Daggerfall Unity returns before stopping the item's held enchantments, so once guns can carry enchantments (gunenchantments 01) a hotkey swap could leave powers active and stacking. Evidence: ItemEquipTable.cs:215-233; a test in the run showed a ring removed through the item overload left +15 in place. Confidence: high that the quirk exists, medium that the hotkey path will hit it.
