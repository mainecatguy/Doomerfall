# Unity Editor license missing on the dev machine

Priority: unknown
Feature: unknown
Closed: 2026-12-14, Fixed: license check in scripts/overnight/quiet_run.py.

Sources: 20261203-203417-r1-bugfix, 20261203-203417-r2-bugfix (card 03.opus.enchanted-gun-drop.md).

## What is wrong

Since some time between 15:48 and about 20:35 on 2026-12-03, Daggerfall Unity builds fail the Unity license check.

## Evidence

- `daggerfall-unity-master/Logs/cli-build.log`: "No valid Unity Editor license found" and "Failed to connect to local IPC"; exit 21.
- `C:\Users\Patrick\AppData\Local\Unity\Unity.Licensing.Client.log` at 20:51: "Processed 0 license files".
- No `Unity_lic.ulf` or licenses folder under `C:\ProgramData\Unity` or `%LOCALAPPDATA%\Unity`.
- Failed 5 times, on quiet_run's private desktop and with `--user-desktop`. The same command succeeded in that worktree at 15:48.
- The same sources compile with 0 errors under Unity's Roslyn compiler.

## What it could break

Every lane that needs a Daggerfall Unity build, and the verifier's build check, fails until a license is activated again (probably the owner signing in through Unity Hub).

## Confidence

High (as reported) that this is the license and not the code.
