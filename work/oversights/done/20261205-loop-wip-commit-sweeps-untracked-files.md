# Overnight loop WIP commit sweeps untracked files into merge branches

Priority: high
Feature: unknown
Closed: 2026-12-13, fixed: merged in 89d31c31 (oversightfix 06)
Summary: Verdict: clean before any merge; needs a fix card.

Source: 20261204-233432-r2-questrewards (card 02.opus.doom-weapon-rewards.md).

**What is wrong:** The overnight loop commit that saves work in progress picks up untracked files under `Assets/`, including stray build outputs.

**Evidence:** Commit 13c715ee on `agent/questrewards-20261204-233432` contains `daggerfall-unity-master/Assets/Scripts/daggerfall-unity-master/` (`Logs/cli-build.log` and `.meta` files) plus `daggerfall-unity-master.meta`, from a mis-launched Unity build. The log holds the Windows user name, local paths, a licensing pid and a partial license serial. The lane agent could not remove them because its permissions refused every delete command.

**What it could break:** Build outputs, logs, secrets or game-derived files reaching branches meant for merging. These files need removing (`git rm -r` of both paths, then commit) and keeping out of the merged history, for example by squashing.

**Confidence:** High for this instance. The general loop behaviour is inferred from the verifier's report.
