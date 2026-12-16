Priority: unknown
Feature: unknown
Closed: 2026-12-14, Settled: old saves are not supported before release, gamedesign/decisions/20261202-no-old-save-compat-owner.md.

Old Doomerfall saves made inside a dungeon stop loading once that dungeon map is regenerated. Evidence: the owner save41.zds (2026-11-28, dungeon DDSHAT3E) loaded with current UZDoom, launcher and bridge from review\bridge-noloss and the pre-change Daggerfall Unity build. Daggerfall restored its half, then Doom logged Savegame is from a different level and load: FAILED after restore began, and the death menu opened (review\compact-ledgers\run\old41-uz.log and log-old41.txt). Could break: any dungeon save becomes unloadable after a converter or dungeon-cache change, so a game update could cost players their saves. Confidence: high that it happens with this save; medium that the cause is the regenerated map. Source: 20261206-004448-r1-bridge.
