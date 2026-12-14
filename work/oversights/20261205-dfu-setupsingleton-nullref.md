# NullReferenceException in DaggerfallUI.SetupSingleton at startup

Priority: unknown
Feature: unknown

What is wrong: Daggerfall Unity's Player.log shows a NullReferenceException in DaggerfallUI.SetupSingleton (UnityEngine.Component.get_gameObject) at startup in paired runs.

Evidence: review/outdoor-redo/dfu/PortableAppdata/Player.log around line 625. Not checked whether it predates the branch.

Could break: UI setup may be left half done in bridge sessions.

Confidence: low to medium.

Source: 20261205-120643-r1-outdoorredo, 20261205-120643-r2-outdoorredo, 20261205-120643-r3-outdoorredo
