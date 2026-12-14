# Paired tests stall when the display is off (VSync)

Priority: unknown
Feature: unknown

Reported by the batch 28 merge agent, 2026-12-04.

**What is wrong:** the Daggerfall Unity settings the paired test tools use default to `VSync = True`, and the tools have no option to turn it off. When the display sleeps, which is most overnight runs, Daggerfall Unity drops to about 4 fps, and `quiet_console.py newgame` stalls at the bonus skills window.

**Evidence:** batch 28 ran at 4 fps with `nvidia-smi` showing display_active Disabled. Batch 27's stage failed the same way the same night. Batch 26's run, made with the display on, ran at 115 fps. Setting `VSync = False` in each test folder's `dfu\PortableAppdata\settings.ini` fixed it.

**What it could break:** every overnight paired test and merge check. Agents may report false failures or work around it themselves.

**Confidence:** high.
