# Doom's place key for building block 0,0 record 0 is 0; Daggerfall's is 16777216

Priority: medium
Feature: unknown
Summary: Verdict: other key lookups may miss that building; unverified.

- **What is wrong:** Doom's interior place key for the building at block 0,0, record 0 is 0, while Daggerfall Unity names that building 16777216 (BuildingDirectory.buildingKey0).
- **Evidence:** in the house-night run (card 02.opus.building-doors-lock) Doom sent key 0 and Daggerfall's transition found building key 16777216. Source: 20261212-093945-r1-oversightfix. The lock check was fixed for this case.
- **What it could break:** any other feature that looks up a Daggerfall building by Doom's place key (location records, the DFB_PLACE_INTERIOR history in dd_treadmill.cpp) may miss that one building in each town. Not checked.
- **Confidence:** medium.
