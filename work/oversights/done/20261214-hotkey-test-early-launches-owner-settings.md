# Two early test launches may have touched the owner's own Daggerfall Unity settings

Priority: low
Feature: Hotkeys
From: notes/20261214-091343.md
Closed: 2026-12-14, Checked 2026-12-14: the two launches did rewrite settings.ini, settings.bak and KeyBinds.txt in the owner's own Daggerfall Unity folder (11:36 to 11:42). They match the play folder's copies exactly, so nothing looks lost; there is no older copy to compare with. Not checked: the registry preferences. The owner was told.

Two early test launches (about 11:30 to 11:36) of the hotkey armor test ran before the test folder was isolated (`Portable.txt` and the registry isolation). Both were stock builds with the product name "Daggerfall Unity", so they may have read or written the owner's own Daggerfall Unity settings and registry preferences. The agent could not check, because that folder was outside its allowed paths.

Confidence: possible, not checked.
