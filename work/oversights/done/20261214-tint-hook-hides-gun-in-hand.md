# Gun in hand possibly not drawn when the tint hook is active

Priority: high
Feature: Gun materials
From: 01.opus.port-to-engine.md
Closed: 2026-12-14, False alarm: the test's screenshot script fired before the weapon switch ended (its waits did not count tics). Settled in work/notes/20261213-222034.md; the gun shows in hand with its Daedric flash.

In standalone DRLA with the gunflash branch build, through quiet_run screenshots, the weapon sprite was missing whenever DD_TintWeaponSprite (UZDoom/src/dd_tint.cpp) built and waited for a set for the ready gun. It happened with a loaded ammo, with a forced material and no ammo, and even when the hook handed back the original sprite. Without the hook the gun shows. The returned texture was valid (done, 79x86, 2928 opaque pixels). It could make every tinted gun invisible in hand, or be a quirk of screenshots on the private desktop. Not compared against an integration build. Confidence real in normal play: low to medium. Play-test list: work/notes/20261213-222034.md. Source: 20261213-222034-r1-gunflash.
