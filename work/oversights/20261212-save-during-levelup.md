# A Doom save can store a half-finished level-up (level raised, bonus points lost)

Priority: medium
Feature: Saving and loading; Levelling up
Summary: Verdict: unverified.

A Doom save can store a half-finished level-up. The character sheet raises Level and MaxHealth as soon as it opens but keeps bonus points only in the window until Exit. If Doom saves while the sheet is open but not yet on screen (Daggerfall 0.25 s wait before asking Doom to show it, or a door hand-off delaying the menu), the save holds the raised level without the points, which are lost. Evidence: DoomerfallSave.RefusalReason refuses only when not in play, saving prevented, player dead, or HP events pending; it ignores open Daggerfall windows. DaggerfallCharacterSheetWindow.UpdatePlayerValues does Level++ at once. Could break: permanent loss of level-up points in saves. Confidence about 60 percent, not reproduced. Source: 20261212-084855-r1-levelup (card 02.opus.clean-loads).
