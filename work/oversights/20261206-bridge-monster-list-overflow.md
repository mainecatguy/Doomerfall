# Bridge could overflow on a place with very many recorded deaths

Priority: unknown
Feature: unknown

What is wrong: each monster-list row is one 64-byte bridge event. The bridge holds 4,096 ring slots plus 16,384 outbox slots before it faults (bridge/doomerfall_bridge.h). The list sent on entering a place has one row per death recorded there, so a place with over about 20,000 recorded deaths would overflow the bridge in a single list.

Evidence: report 20261205-235945-r1-bridge (card 01.opus.quest-foe-deaths-sent-once). Predates that change and is only partly eased by it.

Could break: entering a heavily slaughtered place could fault or drop bridge events and desync the engines.

Confidence: medium. Not checked whether the bridge drops events or faults first.
