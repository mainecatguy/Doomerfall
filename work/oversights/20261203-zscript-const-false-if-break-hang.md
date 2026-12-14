# Constant-false if with break inside a ZScript switch can silently stop or hang UZDoom

Priority: medium
Feature: unknown

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 13 of the old index, repeats: 0):

**A constant-false `if` with `break` inside a ZScript `switch` can silently stop or hang UZDoom.** Found twice tonight: the harness lane's `MDHarness.WorldTick` never ran, and the Doom items lane reproduced a hang standalone with `const LOADRUN = 0; ... if (LOADRUN) break;` (`review\doom-items\run\log-solo4.txt`, `log-solo5.txt`). Setting the constant to 1, or moving the check out of the `switch`, fixed both. Any Doomerfall or mod script with this pattern could hang the game with no error. Confidence medium-high that the pattern triggers it, cause in the compiler or VM not investigated.
