# Daggerfall runs at about 250 ms per frame after a -dfflow load with VSync on

Priority: unknown
Feature: unknown

Source: 20261203-193341-r2-loadfreeze, 20261203-193341-r3-loadfreeze

**What is wrong:** after a -dfflow load, Daggerfall Unity runs at about 250 ms per frame on quiet_run's private desktop with VSync on. New Game on the same desktop runs at 8.5 ms; 11-28 builds ran at about 9 ms after a load. With VSync off, frames are about 0.23-0.25 ms (other cases not rerun), which suggests VSync waiting rather than game code. Root cause not established.

**Evidence:** work/notes/20261203-193341.md, section "Daggerfall runs at about 4 fps after any load"; D:\dev\DoomDaggerfall-loop\review\loadfreeze\test\m-building-m0\df.log from about line 76; novsync-building-m0\df.log. Existing problem, not introduced or fixed by the loadfreeze diff.

**What it could break:** if it also happens on a real desktop, a 7-9 s fade after every load and quests ticking at about 4 per second (about 40% speed). Needs a play test of a load on a visible desktop.

**Confidence:** high for the private desktop, low for real play.
