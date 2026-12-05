# Paired door entry can put Daggerfall in a different dungeon than Doom

Severity: critical. Verdict: needs a fix card (unverified; 2 of 10 runs).

What is wrong, evidence, what it could break, confidence (original report, line 110 of the old index, repeats: 2):

[20261128-075500-r1-passiveguards, 20261128-075500-r2-passiveguards] Paired door entry can put Daggerfall in a different dungeon from Doom, which if it happens in real play would desync quests, loot, the monster ledger and saves (hurdle 2). Evidence: in 2 of 7 (r1), later 2 of 9 (r2), castle paired runs (group 9183, Daggerfall castle door, target 1291010263) Doom loaded DDSHE51Z while df.log said 'Daggerfall is in dungeon Ripwych Commons ... gps 6766469,9420676' (good runs: 'dungeon Daggerfall ... gps 6805542,9399168'); see review/passive-guards/test/last-run.txt (08:19 run, overwritten later) and earlier run-9183 df.log files. Confidence: medium that it is a real desync and not only a test harness quirk, since the door harness picks the door the same way each run.
