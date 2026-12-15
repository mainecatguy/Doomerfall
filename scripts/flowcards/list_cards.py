#!/usr/bin/env python3
"""FlowCards list script for Doomerfall (`.flowcards/config.json` names it). Prints the cards in each state as JSON:
{"states": [{"name": "refinement", "cards": ["work/refinement/a.md", ...]}, ...]}

The states come from scripts/tracking/tracking.py's folders:
  backlog     work/backlog/
  refinement  work/refinement/ (the owner's "staging")
  planning    work/planning/<lane>/, with its held/ and ran/ folders
  todo        work/queue/<lane>/, with its held/ and ran/ folders (work/todo.md lists those too)
  done        closed items: work/backlog/done/, work/refinement/archive/, work/queue|planning/<lane>/done/
  rejected    closed items whose Closed line says "rejected", archived with the other closed items

Questions, oversights and files in `unsorted` folders are not cards, so FlowCards does not show them.
Standard library only. Works on the checkout FLOWCARDS_PROJECT (or the current folder) names. move_card.py moves cards.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(os.environ.get("FLOWCARDS_PROJECT") or ".").resolve()
sys.path.insert(0, str(ROOT / "scripts" / "tracking"))
import tracking  # noqa: E402

STATES = ["backlog", "refinement", "planning", "todo", "least", "done", "rejected"]
LEAST = "least-priority"  # work/least-priority/: not tracking.py items, one file each, listed in work/least-priority.md


def is_rejected(item):
    return bool(re.match(r"[^,]*,\s*rejected\b", item.get("Closed"), re.I))


def state_of(item):
    """The FlowCards state of a tracking item, or None if FlowCards does not show it."""
    if item.kind not in ("card", "plan"):
        return None
    if item.place == "done":
        return "rejected" if is_rejected(item) else "done"
    if item.place in ("todo", "planning", "held", "ran"):
        return "planning" if item.kind == "plan" else "todo"
    return item.place if item.place in ("backlog", "refinement") else None


def main():
    states = {name: [] for name in STATES}
    for item in tracking.Work(ROOT).items:
        state = state_of(item)
        if state:
            states[state].append(f"work/{item.rel}")
    states["least"] = sorted(f"work/{LEAST}/{p.name}" for p in (ROOT / "work" / LEAST).glob("*.md"))
    print(json.dumps({"states": [{"name": n, "cards": c} for n, c in states.items()]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
