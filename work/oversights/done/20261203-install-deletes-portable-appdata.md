# install.py on the play folder may delete dfu\PortableAppdata (settings and binds)

Priority: medium
Feature: unknown
Closed: 2026-12-14, by 01.sonnet.keep-players-settings.md in lane installkeep

Severity: medium. Verdict: needs a fix card (from code reading, not run).

What is wrong, evidence, what it could break, confidence (original report, line 146 of the old index, repeats: 0):

[build19, 2026-11-28] `scripts/play/install.py` run on the play folder would delete `dfu\PortableAppdata` (the owner's Daggerfall settings and binds). Confidence: high from code, not run.
