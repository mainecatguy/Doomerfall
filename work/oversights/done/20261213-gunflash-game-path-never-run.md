# Gun flash game-side path never run with a loaded ammo

Priority: high
Feature: Gun materials
From: 01.opus.port-to-engine.md
Closed: 2026-12-14, Done in gunflash 01's second run: the game's own path gives 0 differing pixels for all 97 guns (work/notes/20261213-222034.md).

UZDoom/src/dd_tint.cpp (DD_TintLoadedAmmo, PlanFlashes, FlashLayers, FlashFrame, canvas textures via SetOffsets/SetDisplaySize, Convert no-material branch, sets keyed by ammo) has never run with a loaded ammo. Parity with the Python is proven only for dd_flash.cpp fed the Python's inputs (0 differing pixels, 97 guns). Unchecked: old vs new output for guns without the new flash, energy guns, floor guns, inventory pictures; colour table built from cropped sources vs Python's full sprites. Reload path dd_items.cpp DFB_KIND_AMMO_LOADED -> DD_TintLoadedAmmo never seen in a paired game. Also cost: about 11 MB cached per firing frame, 640x480 canvases, whole set reconverted on ammo change while frame waits (left to parts 2-4). Confidence at least one wiring bug: moderate. Notes: work/notes/20261213-210608.md, Verifier rejection.
