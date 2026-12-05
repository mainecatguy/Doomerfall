# Daggerfall's hidden wanderer pool still runs in bridge sessions

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 10 of the old index, repeats: 0):

**Daggerfall's hidden wanderer pool still runs during bridge sessions.** `StreamingWorld.cs` adds a `PopulationManager` to every town, and nothing in Doomerfall turns it off, so `MobilePersonNPC`s spawn that Doom never draws. Quest or guard logic that looks for them (see `PlayerEntity.cs`) could misbehave, and they cost CPU. Reported by the townspeople lane. Confidence medium.
