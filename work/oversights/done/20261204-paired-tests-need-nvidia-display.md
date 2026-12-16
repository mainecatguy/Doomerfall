# Paired tests fail when the TV is off: Daggerfall Unity falls back to the AMD iGPU

Priority: unknown
Feature: unknown
Closed: 2026-12-14, Fixed: commit f37af08a.

Found by the manager's diagnosis agent, 2026-12-04, while merging batch 34.

**What is wrong:** with the LG TV off or on another input (Windows shows only a 1707x960 `WinDisc` screen), Daggerfall Unity creates its D3D11 device on the AMD Radeon iGPU, while UZDoom stays on the RTX 5080 (Vulkan). Daggerfall's menu never reaches Doom (no `ui latency` lines, black Doom screenshots), so the paired New Game check stops at the first DaggerfallMessageBox.

**Evidence:** `graphicsDeviceName` in each stage's `dfu\PortableAppdata\Player.log`: NVIDIA in every run up to 08:12, AMD from 08:44. The batch 33 stage passed at about 08:10 and failed when rerun the same way after 08:45. Kernel-Power 566 events at 08:30 and 08:40 (session changes). `-gpu 0` and `-gpu 1` did not help.

**What it could break:** every paired test and merge check while the display is off, including overnight runs. Related: `20261204-paired-tests-vsync-display-off.md`.

**Fix options (owner's call):** keep a display active (or an HDMI dummy plug), or set the Windows per-app GPU preference to High performance for `DaggerfallUnity.exe`.

**Confidence:** high that Unity switched GPUs; medium that the GPU switch is the whole cause.
