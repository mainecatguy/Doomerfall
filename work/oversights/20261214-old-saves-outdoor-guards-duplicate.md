# Old saves still duplicate outdoor guards after loading

Priority: medium
Feature: unknown
From: queue/guardsload/done/01.opus.guards-after-loading.md

Saves made before the guard-list change hold no guard list, so loading them still loses every guard. Outdoors the restored Daggerfall copies come back as new guards with new ids and are not made inert (Daggerfall ScanOutdoors resends them). Evidence: street run before the second fix showed 6 guards after loading 3 (3 restored by Doom plus 3 sent again). Could break old saves near the city watch with duplicate or reset guards, not a crash. Confidence: high. Report 20261214-104318-r1-guardsload.
