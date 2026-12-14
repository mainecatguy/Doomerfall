# Homes and guard patrol stops are still drawn from buildings with no street door (490 shows and hides logged)

Priority: medium
Feature: unknown
Closed: 2026-12-14, by 05.opus.real-homes-and-places.md in lane townspeople
Summary: Verdict: needs a fix card.

Homes and guard patrol stops can be buildings with no street door (research bug B2). New hangouts skip door-less buildings; homes and patrol stops do not.

Evidence: Townsfolk.cs MakePerson, `p.home = homes[r.Next(homes.Count)]`. The Daggerfall city sweep logged 490 shows and hides at places with no street door.

Could break: townspeople appearing and vanishing at places with no door. Confidence: high.

Source: 20261212-111907-r1-townspeople (card 04.opus.hangouts-by-size).
