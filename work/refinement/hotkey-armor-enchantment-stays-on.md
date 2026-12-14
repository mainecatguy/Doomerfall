# Taking armor off by hotkey stops its enchantment

Priority: medium
Feature: unknown

Draft, not approved. Priority: medium (proposed). Model: opus. Lane: `hotkeyarmor` 01.
Feature: Hotkeys
Closes: 20261203-unequip-keeps-enchantments.md

Taking a piece of armor off with a hotkey seems to leave its enchantment running, so putting it on and off could stack the
effect. Found by reading the code and a test with a ring; not yet seen with armor in play. Check every hotkey that takes
something off, and fix what's wrong.

Done when:
- A test takes enchanted armor off and on by hotkey several times: the effect is on only while it's worn, and never stacks.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
