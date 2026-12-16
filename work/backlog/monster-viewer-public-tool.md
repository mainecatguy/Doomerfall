# Release the monster viewer as a public tool

Priority: unknown
Feature: none
Summary: a clean, separate download that reads monster data straight from PK3 files or folders.

**Waiting on:** the owner's notes on the viewer and the nobleed tag, both in the "Monster viewer and nobleed tag" session, and the viewer being merged. It is in
`tools/monster_viewer` on branch `claude/monster-viewer-e9a61e`.

Owner's words (2026-12-14, said in that session and passed on by it):
- "okay measage product owner to make a releasable tool a backlog item"
- "I would like this to be a tool we can hand off to the public"
- "its own separate tool with its own release"
- "by directly reading the monster data out of the PK3s"
- "a clean released tool that just reads PK3s or PK3 folders"
- "we definitely don't refer to "Claude" or "AI" in the tool"

Today the viewer reads unpacked copies of the mods and needs one hidden UZDoom run, with this computer's paths and the mod names written in.

That session's suggestions, which the owner has heard but not approved:
- Let people pick their own WAD and mods.
- Make the Doomerfall encounter data an optional add-on.
- Package it as one download, in its own repository.
- Support mods written in DECORATE first. How hard ZScript mods would be is unknown.
