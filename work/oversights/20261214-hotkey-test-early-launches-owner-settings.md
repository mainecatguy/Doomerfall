# Two early test launches may have touched the owner's own Daggerfall Unity settings

Priority: low
Feature: Hotkeys
From: notes/20261214-091343.md

Two early test launches (about 11:30 to 11:36) of the hotkey armor test ran before the test folder was isolated (`Portable.txt` and the registry isolation). Both were stock builds with the product name "Daggerfall Unity", so they may have read or written the owner's own Daggerfall Unity settings and registry preferences. The agent could not check, because that folder was outside its allowed paths.

Confidence: possible, not checked.
