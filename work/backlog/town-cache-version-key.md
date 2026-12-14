# Town and dungeon cache: converter version key (pre-release)

Priority: unknown
Feature: unknown
Section: Late development polish
Summary: pre-release; rebuild cached places when the converter changes.

Owner (2026-12-03): pre-release backlog. The town and dungeon cache has no converter version key
(`dd_towncache.cpp`), so converter fixes never reach places already cached. Before release, add a version key so stale
cache entries are rebuilt. Oversight: `work/oversights/20261203-town-cache-no-converter-version*.md`.
