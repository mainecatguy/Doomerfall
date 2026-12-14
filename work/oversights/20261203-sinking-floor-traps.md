# Sinking-floor traps may never fire (coarse 16-unit collision grid)

Priority: medium
Feature: unknown

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 14 of the old index, repeats: 0):

**Sinking-floor traps may never fire.** The 69 action 1 sinking TRP tiles (walk-on, axis 11) still use the coarse 16-unit collision grid, so their walking surface probably sits 16 units above the visible tile and the walk-on trigger may never fire. This is the bug the trapdoor work fixed for hinged tiles. It could break sinking-floor traps in about 69 dungeons. Confidence medium, from code reading only.
