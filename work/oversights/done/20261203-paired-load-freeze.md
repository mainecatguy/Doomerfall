# Loading a save can leave paired games frozen (Doom maptime stuck)

Priority: critical
Feature: unknown
Closed: 2026-12-14, Does not reproduce: 34 of 34 paired runs passed on every load path, commit 8146fb15.

Severity: critical. Verdict: needs a fix card (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 8 of the old index, repeats: 5):

**Launching UZDoom with `-loadgame` on a Doomerfall save can leave the game frozen.** In `review/item-pickup/run/log-loaded.txt`, the bridge reported both games resumed, but `maptime` stayed at 66 while `gametic` kept rising, and Daggerfall stayed disengaged outside the dungeon. The `-dfloadtest resume:` path works with the same save. This could break command-line or shortcut loads. Confidence medium, seen in one setup and not investigated.
