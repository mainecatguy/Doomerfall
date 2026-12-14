# Hotkey check uses plain squares only

Priority: unknown
Feature: Pickups
Section: Inventory
Summary: A taken gun should fill its key when the plain squares are empty; today Ctrl and Alt also block it. Low value, waits on tokens.

Waiting on: the owner deciding it is worth the tokens (owner, 2026-11-26: "kinda low value high token cost
potentially").

A taken gun goes on its Doom slot key and is drawn only when the key "has no hotkeys yet". As merged (`bc3242e`), all
five squares (three plain, Ctrl, Alt) must be empty, so a potion on Ctrl+3 stops a gun filling key 3. The owner meant
only the plain squares (`gamedesign/decisions/20261126-hotkeys-plain-squares-owner.md`). Change the check to the plain
squares.
