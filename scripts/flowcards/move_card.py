#!/usr/bin/env python3
"""FlowCards move script for Doomerfall (`.flowcards/config.json` names it): move_card.py CARD STATE

Moves one card through scripts/tracking/tracking.py, which renames it, rebuilds the lists and checks the rules. On
success the last line printed is the card's new path. When tracking.py refuses, its reason goes to stderr and the exit
code is not 0, so FlowCards shows the reason and leaves the card where it is. States: see list_cards.py.

- backlog, refinement: `tracking.py move`. A card that was in a lane needs a reason; it gets "the owner moved it back
  with FlowCards".
- todo, planning: `tracking.py move --as <lane>/<NN>.<model>.<name>.md --approved <today>`. Lanes are someone else's job
  (owner, 2026-12-14: "it just gets moved"), so the card must already name them: its lane ("Lane: x", or the lane in a
  sent-back card's file name) and its model ("Model: opus"). Without them the send is refused with that reason. NN is
  the lane's next number. The approval date is the day of the send (open question for the owner).
- done, rejected: `tracking.py close --why "closed|rejected by the owner in FlowCards"`. A closed card's Closed line
  says which. Between done and rejected only that line changes. Refused while an open question names the card on its
  `Holds up:` line, since tracking.py check would then report the question.
- Reopening a closed card takes its Closed line out.
- least (Least Concern, owner 2026-12-15): `work/least-priority/` is not a tracking.py folder. A send there moves the
  file into it and adds its line to `work/least-priority.md`; a send out moves it to refinement first (then on through
  tracking.py) and takes the line out. Either is undone if tracking.py check then reports a new problem.

Standard library only. Works on the checkout FLOWCARDS_PROJECT (or the current folder) names.
"""
import re
import subprocess
import sys
from datetime import date

from list_cards import LEAST, ROOT, STATES, state_of, tracking

WHY = {"done": "closed by the owner in FlowCards", "rejected": "rejected by the owner in FlowCards"}
BACK = "the owner moved it back with FlowCards"


def lane_name(w, item, top):
    """The --as value for a move into work/<top>/ (queue or planning): <lane>/<NN>.<model>.<name>.md."""
    slug, lane = item.slug, item.lane
    sent_back = re.fullmatch(r"([a-z0-9][\w-]*?)-(\d\d)-(.+)", item.path.stem)
    # A card sent back from a lane is named <lane>-<NN>-<name>.md
    if not lane and sent_back and (item.get("Sent back") or any((w.work / f / sent_back.group(1)).is_dir() for f in tracking.LANES)):
        lane, slug = sent_back.group(1), sent_back.group(3)
    if not lane:
        named = re.search(r"(?im)(?:^|[.!]\s+)\W{0,2}lane\W{0,2}:\W{0,2}`?([a-z0-9][\w-]*)", item.text)
        if not named:
            raise tracking.Refused("the card names no lane. Add a line \"Lane: <lane>\" to it, or move it with tracking.py --as")
        lane = named.group(1).lower()
    if item.lane and item.rel.split("/")[0] == top:
        return f"{lane}/{item.path.name}"  # already a card of that folder (held, ran or done): keep its name
    model = re.search(r"(?i)\bmodel\W{0,4}:\W{0,4}`?(opus|sonnet|haiku|fable)\b", item.text)
    if not model and not item.lane:
        raise tracking.Refused("the card names no model. Add a line \"Model: opus\" (or sonnet, haiku) to it, or move it with tracking.py --as")
    # A lane card going to the other lane folder keeps the model in its name
    model = model.group(1).lower() if model else item.path.name.split(".")[1]
    numbers = [int(p.name.split(".")[0]) for folder in tracking.LANES for p in (w.work / folder / lane).rglob("*.md")
               if re.match(r"\d+\.", p.name)]
    return f"{lane}/{max(numbers, default=0) + 1:02d}.{model}.{slug}.md"


def run_tracking(*args):
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "tracking" / "tracking.py"), *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout, done.stderr


def set_closed(rel, value):
    """Changes or (with None) takes out the Closed line, and remakes the lists, under tracking.py's lock."""
    with tracking.Lock(ROOT / "work"):
        w = tracking.Work(ROOT)
        w.by_rel[rel].set({"Closed": value})
        w.load()
        return w.write_lists()


LIST = ROOT / "work" / "least-priority.md"


def problems():
    code, out, err = run_tracking("check")
    return {line for line in out.splitlines() if line.startswith("`")}  # one line per problem


def subject(path):
    title = re.search(r"(?m)^#\s+(.+)$", path.read_text(encoding="utf-8"))
    return title.group(1).strip() if title else path.stem


def shift(src, dst, line_in):
    """Moves a file between work/least-priority/ and another work folder, keeping work/least-priority.md in step and
    undoing it all if tracking.py check reports a problem it did not have before."""
    if dst.exists():
        raise tracking.Refused(f"work/{dst.relative_to(ROOT / 'work').as_posix()} already exists")
    before = problems()  # not under tracking.py's lock: check takes it
    listing = LIST.read_text(encoding="utf-8")
    name = (dst if line_in else src).name
    line = f"- [{subject(src)}]({LEAST}/{name})"
    if line_in:
        text = listing.rstrip("\n") + "\n" + line + "\n"
    else:
        text = "".join(l for l in listing.splitlines(True) if f"]({LEAST}/{name})" not in l)
    src.rename(dst)
    LIST.write_text(text, encoding="utf-8")
    run_tracking("lists")  # backlog.md, features.md and the rest link the card where it was
    new = problems() - before
    if new:
        dst.rename(src)
        LIST.write_text(listing, encoding="utf-8")
        run_tracking("lists")
        raise tracking.Refused("tracking.py check would report: " + "; ".join(sorted(new)))


def move(card, state):
    if state not in STATES:
        raise tracking.Refused(f"FlowCards has no state called {state} in this project")
    rel = re.sub(r"^(\./)?work/", "", card.replace("\\", "/"))
    if rel.startswith(f"{LEAST}/"):
        src = ROOT / "work" / rel
        if not src.is_file():
            raise tracking.Refused(f"{card} is not a card FlowCards shows here")
        if state == "least":
            return f"work/{rel}"
        shift(src, ROOT / "work" / "refinement" / src.name, False)
        out = f"work/{rel} -> work/refinement/{src.name}"
        return out if state == "refinement" else out + "\n" + move(f"work/refinement/{src.name}", state)
    if state == "least":
        w = tracking.Work(ROOT)
        item = w.by_rel.get(rel)
        if not item or not state_of(item):
            raise tracking.Refused(f"{card} is not a card FlowCards shows here")
        if item.place == "done":
            raise tracking.Refused("reopen the card first (send it to backlog or refinement)")
        src = ROOT / "work" / rel
        shift(src, ROOT / "work" / LEAST / src.name, True)
        return f"work/{rel} -> work/{LEAST}/{src.name}\nwork/{LEAST}/{src.name}"
    w = tracking.Work(ROOT)
    item = w.by_rel.get(re.sub(r"^(\./)?work/", "", card.replace("\\", "/")))
    if not item or not state_of(item):
        raise tracking.Refused(f"{card} is not a card FlowCards shows here")
    if state_of(item) == state:
        return f"work/{item.rel}"
    closed = item.get("Closed")  # read now: the file moves below
    if state in ("done", "rejected") and item.place == "done":
        return set_closed(item.rel, f"{date.today().isoformat()}, {WHY[state]}") + f"\nwork/{item.rel}"
    if state in ("done", "rejected"):
        waiting = [q.rel for q in w.at("question") if any(w.find(ref) is item for ref in q.many("Holds up"))]
        if waiting:  # closing it would leave them holding up a finished card, which tracking.py check reports
            raise tracking.Refused(f"open questions hold this card up: {', '.join(waiting)}. Answer or drop them first")
        args = ["close", f"work/{item.rel}", "--why", WHY[state]]
    else:
        args = ["move", f"work/{item.rel}", state]
        if state in ("todo", "planning"):
            args += ["--as", lane_name(w, item, "planning" if state == "planning" else "queue"),
                     "--approved", date.today().isoformat()]
        elif item.lane:
            args += ["--why", BACK]
    code, out, err = run_tracking(*args)
    if code:
        raise tracking.Refused((err or out).strip().removeprefix("Refused: ").rstrip("."))
    moved = re.search(rf"(?m)^{re.escape(item.rel)} -> (\S+)$", out)
    rel = moved.group(1) if moved else item.rel
    if closed and state not in ("done", "rejected"):
        out += "\n" + set_closed(rel, None)
    return f"{out.strip()}\nwork/{rel}"


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        print(move(*argv))
        return 0
    except tracking.Refused as refusal:
        print(f"Refused: {refusal}.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
