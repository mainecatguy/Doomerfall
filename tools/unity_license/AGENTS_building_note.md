# AGENTS.md addition (goal step 7), for the manager to paste

**Where:** `AGENTS.md`, section `## Building`, directly after the paragraph that starts
`Success means \`daggerfall-unity-master/Logs/cli-build.log\` contains \`CliBuild result: Succeeded\`.` and before
`## Verification`. Leave one blank line before and after it.

**Apply it only after `tools/unity_license/quiet_run.patch` is applied**, because the note describes what the patched
quiet_run does.

**Exact text to add (one paragraph):**

```
**Unity licensing is handled by quiet_run.** Before every Unity editor launch (`Unity.exe` from `PATH`, or the full `...\Editor\Unity.exe` path) it makes sure Unity Hub's licensing helper serves the license, starting it outside every lane if needed, and retries once on a license failure (`tools/unity_license/`). Do not work around a license failure any other way: no signing in, no manual activation, no killing Hub, no ULF edits. If quiet_run still reports a license failure after its retry, report `BLOCKED` with the quiet_run output.
```
