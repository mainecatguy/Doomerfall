# Overnight supervisor does not start planning lanes

Priority: unknown
Feature: unknown
Section: Left over from finished cards
From: 01.opus.planning-stage.md

Planning items in `work/planning/<lane>/` run when a lane is started with `queue.ps1`, but the unattended supervisor `scripts/overnight/overnight.ps1` only starts lanes from `work\queue`, so it never picks them up. The worker was not allowed to edit `scripts/overnight/`. The project viewer (`D:/dev/project-viewer`) was also not checked and may not show planning items. See `work/notes/20261214-205304-planningstage.md`, "What remains".
