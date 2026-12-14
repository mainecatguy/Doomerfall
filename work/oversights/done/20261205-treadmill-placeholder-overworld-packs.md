# Treadmill placeholder overworld packs may still spawn beside grid packs

Priority: high
Feature: Outdoor packs
Closed: 2026-12-14, by 04.opus.remove-old-placeholder-packs.md in lane outdoorpacks

What is wrong: the old outdoor branch removed the treadmill's placeholder overworld packs (`dd_treadmill.cpp` BuildSeeds, read from the DDWLDCFG `packchance`, `packsize` and `classes` settings), citing an owner rule of 2026-12-02 that the overworld has no standing packs of its own. That code is still on integration and in the new outdoor packs branch.

Evidence: report 20261205-174224-r1-outdoorredo. Test runs saw no extra monsters near Privateer's Hold. The DDWLDCFG data was not checked.

Could break: if a shipped DDWLDCFG lump lists classes, those seeded packs would appear alongside the grid packs and add to density.

Confidence: low to medium that it matters.

Update from 20261214-093958-r1-outdoorpacks: a console dump (tools/outdoor_packs/walkback.zs, netevent wb) on DDOVER01 listed 38 living Doom monsters 3,700-8,000 units from the player, spawned by the DDMON spawner and not grid packs. Suspect old overworld.pk3 DDWLDCFG data in the questbotb-session play folder, or dd_treadmill.cpp still seeding. Not investigated; confidence medium.

Checked by the manager, 2026-12-14: confirmed. The overworld.pk3 in the owner's play folder (2026-12-13) and in the two-game test stage both hold
`packchance 0.2`, `packsize 12`, `classes ZombieMan,ShotgunGuy,DoomImp,Demon`. `tools/overworld/gen_overworld.py` defaults to these and
`scripts/play/install.py` does not override them; `BuildSeeds` in `UZDoom/src/playsim/dd_treadmill.cpp` still runs. So about one countryside chunk in
five gets 12 extra monsters beside the grid packs. `work/queue/outdoorpacks/done/02.opus.one-outdoor-monster-system.md` says these packs go away
(owner agreed, 2026-12-02); that part was missed. Confidence: high.
