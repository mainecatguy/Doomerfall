"""Keeps the work-tracking files in order. Every item is one markdown file in work/, and its status is determined by its folder.

  lists                        remake todo.md, backlog.md, questions.md, suspectedoversights.md and the
                               "Open work" lines in features.md
  check                        report problems (also written to work/tracking-check.md). Exit 1 if there are any
  move ITEM PLACE              PLACE: backlog, refinement, planning, todo, held
  finish CARD...               once after each group of merges: close the cards and everything they close, then start the
                               note taker on what was merged since the last time
  close ITEM... --why TEXT     close an item without a merge

ITEM is a path in work/, or just the file name. The header lines are described in work/product-owner.md, "Writing cards".
Planning (work/planning/<lane>/) runs like todo, but its worker writes a proposal and a card instead of building the item
(work/planning-worker.md).
Standard library only. Works on the checkout it is in, one command at a time (work/.tracking.lock).
"""
import argparse
import os
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

LEVELS = ["urgent", "critical", "very high", "high", "medium-high", "medium", "unknown", "medium-low", "low",
          "very low", "extremely low"]  # the project viewer reads the same words
STATUSES = ["planned", "started", "playable", "done (agent)", "done (owner)"]
KEYS = ["Priority", "Feature", "Section", "Order", "Approved", "Held", "Sent back", "Closes", "Holds up", "From",
        "Proposal", "Closed", "Summary"]
REFS = ["Closes", "Holds up", "From"]  # header lines that name other items
LANES = ("queue", "planning")  # work/<this>/<lane>/[held|ran|done/]NN.model.name.md
CARDS = ["refinement", "planning", "todo", "held", "ran"]
OPEN = CARDS + ["backlog", "question", "concern"]
FOLDERS = {"backlog": "backlog", "refinement": "refinement", "questions": "question", "oversights": "concern"}
PARTS = ["Why I'm asking"]
MARK = "<!-- Written by scripts/tracking/tracking.py from here down. Do not edit: change the item's own file. -->"
BACKLOG_SECTIONS = ["Engine bridge", "MVP", "NPCs", "Overworld and towns", "Dungeons", "Inventory",
                    "Collision and combat polish", "Magic", "Before initial release", "After initial release",
                    "Late development polish", "Left over from finished cards"]
PLAYTEST = {"Test save": "none", "Playtested": "not done", "Feedback": "not done"}  # in each feature, after "Checked"
DOCS = [":!work", ":!gamedesign", ":!*.md"]  # changing only these needs no finish
TODAY = date.today().isoformat()
# Put at the top of an item when it moves to planning, and taken out when it leaves. The worker gets the item's file as its goal.
PLAN_START, PLAN_END = "## Planning task", "<!-- End of the planning task. tracking.py adds and removes it. -->"
PLAN = PLAN_START + """

The owner sent this item to planning on {approved}. Do not build it. Follow `work/planning-worker.md`: research the code, write a
proposal with the implementation details and architecture in `work/proposals/{slug}.md`, then write the card from it in
`work/refinement/{slug}.md` for the owner's review. Everything after this section describes the item to plan; its "Done
when", if it has one, is for the card you write, not for this task.

Done when (planning): `work/proposals/{slug}.md` and `work/refinement/{slug}.md` exist and follow `work/planning-worker.md`, the
card names the proposal on its `Proposal:` line, and nothing outside `work/` changed.
""" + PLAN_END


class Refused(Exception):
    """The command was not carried out, and why."""


# ---- files ----

def read(path):
    return path.read_bytes().decode("utf-8-sig", errors="replace").replace("\r\n", "\n")


def retry(action):
    """Windows refuses to replace a file while another program has it open, so try for a few seconds."""
    for _ in range(50):
        try:
            return action()
        except PermissionError:
            time.sleep(0.1)
    return action()


def write(path, text, keep_time=False):
    """Replaces the file in one step, keeps its line endings, and does nothing when nothing changed."""
    old = path.read_bytes() if path.exists() else b""
    if old and read(path) == text:
        return False
    times = (path.stat().st_atime, path.stat().st_mtime) if old else None
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes((text.replace("\n", "\r\n") if b"\r\n" in old else text).encode("utf-8"))
    retry(lambda: os.replace(temp, path))
    if keep_time and times:
        os.utime(path, times)
    return True


class Lock:
    """One tracking command at a time. The system releases it if the process dies."""

    def __init__(self, work):
        self.path = work / ".tracking.lock"

    def __enter__(self):
        self.file = open(self.path, "a+b")
        for _ in range(600):
            try:
                self.file.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError:
                time.sleep(0.1)
        raise Refused("another tracking command has held work/.tracking.lock for a minute")

    def __exit__(self, *_):
        self.file.close()


# ---- items ----

def header_span(lines, question):
    """Where the header lines are, or where they would go: (first, last + 1)."""
    if question:  # below the last "---", so the owner can ignore them
        rules = [n for n, line in enumerate(lines) if line.strip() == "---"]
        start = rules[-1] + 1 if rules else len(lines)
    else:
        start = next((n for n, line in enumerate(lines) if line.strip()), 0)
        start += lines[start].startswith("# ")
    while start < len(lines) and not lines[start].strip():
        start += 1
    end = start
    while end < len(lines) and re.match(rf"({'|'.join(KEYS)}):(\s|$)", lines[end]):
        end += 1
    # A "Priority:" sentence in an older file is not a header. A real one always has a Feature line.
    return (start, end) if any(line.startswith("Feature:") for line in lines[start:end]) else (start, start)


def place_of(rel):
    """Where an item stands, from its path in work/."""
    parts = rel.split("/")
    if parts[0] in LANES:  # queue/<lane>/[<folder>/]<file>, and the same in planning/
        if len(parts) == 3:
            return "todo" if parts[0] == "queue" else "planning"
        return parts[2] if parts[2] in ("held", "ran", "done") else "unsorted"
    if len(parts) == 2:
        return FOLDERS[parts[0]]
    return "done" if parts[1] in ("done", "archive") else "unsorted"


class Item:
    def __init__(self, work, path):
        self.path, self.rel = path, path.relative_to(work).as_posix()
        self.place = place_of(self.rel)
        top = self.rel.split("/")[0]
        # A planning item and the card it is turned into share a name, but are not the same item in two places.
        self.kind = "plan" if top == "planning" else FOLDERS.get(top, "card").replace("refinement", "card").replace("backlog", "card")
        self.lane = self.rel.split("/")[1] if top in LANES else ""
        self.slug = re.sub(r"^(\w+\.\w+\.|\d{8}-)", "", path.stem)
        self._text = None

    @property
    def text(self):
        if self._text is None:
            self._text = read(self.path)
        return self._text

    def parts(self):
        """(lines before the header, header lines, lines after it)"""
        lines = self.text.rstrip("\n").split("\n")
        start, end = header_span(lines, self.kind == "question")
        return lines[:start], lines[start:end], lines[end:]

    @property
    def fields(self):
        return {key: value.strip() for key, value in (line.split(":", 1) for line in self.parts()[1])}

    def get(self, key):
        return self.fields.get(key, "")

    def many(self, key):
        """The values of a line that can name several things. Features use ";" because their names hold commas."""
        return [v.strip() for v in self.get(key).split(";" if key == "Feature" else ",")
                if v.strip() and v.strip() not in ("none", "nothing", "unknown")]

    @property
    def title(self):
        match = re.search(r"(?m)^# (.+)$", self.text)
        return match.group(1).strip() if match else re.sub(r"^[\d-]+", "", self.path.stem).replace("-", " ").capitalize()

    @property
    def summary(self):
        if self.get("Summary"):
            return self.get("Summary")
        before, _, after = self.parts()
        text = re.sub(r"(?m)^#.*$", "\n", "\n".join(before + after))
        first = next((" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()), "")
        return first if len(first) < 220 else first[:220].rsplit(" ", 1)[0] + " ..."

    @property
    def rank(self):
        level, order = self.get("Priority").lower(), self.get("Order")
        return (LEVELS.index(level if level in LEVELS else "unknown"), int(order) if order.isdigit() else 999,
                self.get("Approved"), self.rel)

    def set(self, values, keep_time=False):
        """Adds, changes or (with None) removes header lines."""
        before, _, after = self.parts()
        fields = {**self.fields, **values}
        new = [f"{key}: {' '.join(str(fields[key]).split())}" for key in KEYS if fields.get(key) is not None]
        while before and not before[-1].strip():
            before.pop()
        while after and not after[0].strip():
            after.pop(0)
        if self.kind == "question" and "---" not in [line.strip() for line in before]:
            before += ["", "---"]
        self._text = "\n".join(before + [""] * bool(before) + new + [""] * bool(after) + after) + "\n"
        write(self.path, self._text, keep_time)

    @property
    def planned(self):
        return PLAN_START in self.text and PLAN_END in self.text

    def set_plan(self, approved=None):
        """With a date, puts the planning task under the header lines. Without one, takes it out."""
        self._text = without_plan(self.text)
        if approved:
            before, header, after = self.parts()
            while after and not after[0].strip():
                after.pop(0)
            plan = PLAN.format(approved=approved, slug=self.slug).split("\n")
            self._text = "\n".join(before + header + [""] + plan + [""] * bool(after) + after) + "\n"
        write(self.path, self._text)


class Work:
    def __init__(self, root):
        self.root, self.work = Path(root), Path(root) / "work"
        self.links_also_in = self.root  # a dry run on a copy points this at the real checkout
        self.load()

    def load(self):
        self.items = []
        for folder, depth in [*((name, 3) for name in FOLDERS), *((name, 4) for name in LANES)]:
            for path in sorted((self.work / folder).rglob("*.md")):
                rel = path.relative_to(self.work).as_posix()
                if (3 if folder in LANES else 2) <= len(rel.split("/")) <= depth and rel != "oversights/archive.md":
                    self.items.append(Item(self.work, path))
        self.by_rel = {item.rel: item for item in self.items}
        self.by_name = {}
        for item in self.items:
            self.by_name.setdefault(item.path.name, []).append(item)
        self.features, name = {}, None
        for line in outside_code(read(self.work / "features.md")):
            if line.startswith("#"):
                name = line[4:].strip() if line.startswith("### ") else None
                if name:
                    self.features[name] = {}
            elif name and re.match(r"- [A-Za-z ]+:", line):
                key, value = line[2:].split(":", 1)
                self.features[name].setdefault(key, value.strip())

    def at(self, *places):
        return [item for item in self.items if item.place in places]

    def find(self, text):
        """The item a path or file name means, even if it has moved to another folder since. None if there is none."""
        text = re.sub(r"^(\./|\.\./)*(work/)?", "", text.strip().strip("`").replace("\\", "/"))
        if text in self.by_rel:
            return self.by_rel[text]
        parts = text.split("/")
        found = self.by_name.get(parts[-1], [])
        if parts[0] in LANES and len(parts) > 2:
            found = [item for item in found if item.lane == parts[1]] or found
        return min(found, key=lambda item: item.place not in OPEN, default=None)

    def need(self, text):
        same = [item.rel for item in self.by_name.get(text, []) if item.place in OPEN]
        if len(same) > 1:
            raise Refused(f"{text} could be any of: {', '.join(same)}. Give the path")
        item = self.find(text)
        if not item:
            raise Refused(f"there is no item called {text} in work/")
        return item

    def covered(self):
        """Backlog items and concerns that an open card will close: {path: card}."""
        return {target.rel: card for card in self.at(*CARDS) for target in map(self.find, card.many("Closes")) if target}

    # ---- lists ----

    def render(self):
        """{path: text} for every file the tool writes."""
        covered = self.covered()

        def line(item, *facts):
            title = item.title.replace("[", "(").replace("]", ")")
            level = item.get("Priority").lower()
            facts = [f"**{level}**" if level in LEVELS and level != "unknown" else "",
                     f"card: `{covered[item.rel].rel}`" if item.rel in covered else "", *facts]
            facts = ", ".join(fact for fact in facts if fact)
            return f"- [{title}]({item.rel}): {item.summary}" + (f" ({facts})" if facts else "")

        def card_line(item):
            return line(item, "**planning**: the worker writes a proposal and a card" if item.kind == "plan" else "",
                        f"lane `{item.lane}`", f"approved {item.get('Approved')}" if item.get("Approved") else "",
                        f"held: {item.get('Held')}" if item.get("Held") else "")

        def group(heading, items, make=line):
            return [f"## {heading}", "", *map(make, items), ""] if items else []

        def ranked(*places):
            return sorted(self.at(*places), key=lambda item: item.rank)

        lists = {}
        ready = [item for item in ranked("todo", "planning") if item.get("Approved")]
        lists["todo.md"] = sum((group(level.capitalize(), [i for i in ready if i.get("Priority").lower() == level], card_line)
                                for level in LEVELS), []) \
            + group("Held until a condition is met", ranked("held"), card_line) \
            + group("Finished running, waiting to be merged", ranked("ran"), card_line)

        drafts = sorted(ranked("refinement"), key=lambda item: bool(item.get("Held")))
        sections = {}
        for item in ranked("backlog"):
            name = "Waiting for a card to be merged" if item.rel in covered else item.get("Section") or "Other"
            sections.setdefault(name, []).append(item)
        order = BACKLOG_SECTIONS + sorted(set(sections) - set(BACKLOG_SECTIONS))
        lists["backlog.md"] = group("Waiting for your approval", drafts, lambda item: line(
            item, f"planned: [proposal]({re.sub(r'^`?(work/)?|`$', '', item.get('Proposal'))})" if item.get("Proposal") else "",
            "sent back" if item.get("Sent back") else "", f"on hold: {item.get('Held')}" if item.get("Held") else "")) \
            + sum((group(name, sections.get(name, [])) for name in order), [])

        # The viewer shows a question's own text only when its line says little more than the title, so the card is not named.
        names, by_feature = [*self.features, "Feature not known"], {}
        for item in self.at("question"):
            name = (item.many("Feature") or [""])[0]
            waiting = self.waiting(item)
            by_feature.setdefault((waiting != "holds up a card", names.index(name) if name in names else -1), []).append(
                f"- {item.title} ({waiting}): [file]({item.rel})")
        lists["questions.md"] = sum((group(names[n] + ("" if later else ", holding up a card"), by_feature[later, n], str)
                                     for later, n in sorted(by_feature)), [])

        concerns = ranked("concern")
        lists["suspectedoversights.md"] = \
            group("No card yet", [i for i in concerns if i.rel not in covered]) \
            + group("A card will fix these", [i for i in concerns if i.rel in covered])

        texts = {self.work / "features.md": self.render_features()}
        for name, lines in lists.items():
            path = self.work / name
            head = read(path).split(MARK)[0].rstrip() if path.is_file() else ""
            texts[path] = f"{head}\n\n{MARK}\n\n" + "\n".join(lines or ["Nothing here.", ""])
        return texts

    def waiting(self, question):
        if question.get("Holds up") == "unknown":
            return "card waiting: ?"
        cards = [card for card in map(self.find, question.many("Holds up")) if card and card.place in OPEN]
        return "holds up a card" if cards else "no card waiting"

    def render_features(self):
        """features.md with each "Open work" line remade from the items that name the feature."""
        work = {}
        for item in self.at(*OPEN):
            for name in item.many("Feature"):
                work.setdefault(name, []).append(item.rel)
        name, fenced, lines = None, False, read(self.work / "features.md").split("\n")
        for n, line in enumerate(lines):
            fenced ^= line.lstrip().startswith("```")
            if not fenced and line.startswith("#"):
                name = line[4:].strip() if line.startswith("### ") else None
            elif not fenced and name and line.startswith("- Open work:"):
                # Keep the order, and entries that are not items, such as future-ideas.md.
                old = [ref for ref in map(str.strip, line.split(":", 1)[1].split(",")) if ref.endswith(".md")]
                old = [self.find(ref).rel if is_item_path(ref) and self.find(ref) else ref for ref in old]
                new = work.get(name, [])
                keep = [ref for ref in dict.fromkeys(old) if ref in new or not is_item_path(ref)]
                lines[n] = "- Open work: " + (", ".join(keep + [ref for ref in new if ref not in keep]) or "none")
        return "\n".join(lines)

    def write_lists(self):
        changed = [path.name for path, text in self.render().items() if write(path, text)]
        return f"lists remade: {', '.join(changed) or 'no changes'}"

    # ---- check ----

    def check(self):
        self.problems, notes = [], []
        covered = self.covered()
        for item in self.at(*OPEN):
            self.check_item(item, covered)
        self.check_two_places(covered)
        self.check_lists()
        self.check_merges()

        for key in ("Priority", "Feature", "Holds up"):
            items = [item for item in self.at(*OPEN) if item.get(key).lower() == "unknown"]
            if items:
                counts = [(place, sum(item.place == place for item in items)) for place in OPEN]
                notes.append(f"{key} unknown: {len(items)} ({', '.join(f'{n} {place}' for place, n in counts if n)})")
        if self.at("unsorted"):
            notes.append(f"In `unsorted` or `proposed` folders, so not on any list: {len(self.at('unsorted'))}")
        write(self.work / "tracking-check.md",
              f"# Tracking check, {time.strftime('%Y-%m-%d %H:%M')}\n\nWritten by `scripts/tracking/tracking.py check`. "
              f"The orchestrator fixes these.\n\n## Problems: {len(self.problems)}\n\n"
              + "".join(f"- {p}\n" for p in self.problems) + "\n## For information\n\n" + "".join(f"- {n}\n" for n in notes))
        return self.problems, notes

    def bad(self, where, text):
        self.problems.append(f"`{where}`: {text}")

    def check_item(self, item, covered):
        bad = lambda text: self.bad(item.rel, text)
        fields = item.fields
        for key, allowed in [("Priority", LEVELS), ("Feature", ["none", "unknown", *self.features])]:
            if key == "Priority" and item.place == "question":
                continue
            value = fields.get(key, "")
            values = [v.strip() for v in value.split(";")] if key == "Feature" else [value.lower()]
            if not value:
                bad(f"has no {key.lower()}")
            elif not set(values) <= set(allowed):
                bad(f"its {key.lower()} \"{value}\" is not " + ("in work/features.md" if key == "Feature" else "a priority"))
            elif item.place in ("todo", "planning") and "unknown" in values:
                bad(f"is in a lane folder but its {key.lower()} is unknown")
        for key in REFS:
            for ref in item.many(key):
                target = self.find(ref)
                if not target and not self.exists(ref, item.path):
                    bad(f"dead link: {key} names {ref}, which does not exist")
                elif key == "Holds up" and target and target.place == "done":
                    bad(f"says it holds up {target.rel}, which is finished")
        for ref in links(without_plan(item.text)):  # the planning task names files its worker has yet to write
            if not self.exists(ref, item.path):
                bad(f"dead link: {ref}")
        proposal = fields.get("Proposal", "").strip("`")
        if proposal and not any((base / proposal).is_file() for base in (item.path.parent, self.work, self.root, self.links_also_in)):
            bad(f"dead link: Proposal names {fields['Proposal']}, which does not exist")
        if item.kind == "plan" and item.place in ("planning", "held") and not item.planned:
            bad("is in planning without its planning task, so its worker would build it. Move it with tracking.py")
        elif item.kind != "plan" and item.planned:
            bad("still has the planning task but is not in planning. Move it with tracking.py, which takes the task out")
        if item.place == "question":
            top = item.text.split("\n---\n")[0]
            missing = [part for part in PARTS if not re.search(rf"\*\*{part}[.:]?\*\*", top)]
            if missing:
                bad(f"has no part called: {', '.join(missing)}")
            if re.search(r"\.(md|cs|zs|cpp|py)\b|\b20\d{6}\b", top):
                bad("has file names or run numbers above the line; move them below it")
            if not fields.get("Holds up"):
                bad("does not say whether a card is waiting on it (Holds up: <card>, or nothing)")
        elif item.place in ("todo", "planning"):
            if not fields.get("Approved"):
                bad("is in a lane folder without the owner's approval date, so it is not on the todo list and lanes skip it")
            if not re.match(r"\w+\.\w+\..+\.md$", item.path.name):
                bad("lanes skip it: the name is not NN.model.name.md")
        elif item.place == "ran" and self.is_merged(item.lane):
            bad("its branch is merged, but the card was not finished (tracking.py finish)")

    def check_two_places(self, covered):
        groups = {}
        for item in self.items:
            if item.place != "unsorted":
                groups.setdefault((item.kind, item.slug), []).append(item)
        for items in groups.values():
            for n, item in enumerate(items):
                # Compare each open item with the closed ones, and each open pair once.
                for other in [o for m, o in enumerate(items) if o.place == "done" or (m > n and o.place in OPEN)]:
                    if item.place not in OPEN or item.rel in covered or other.rel in covered:
                        continue
                    if other.place == "done" and item.lane and other.lane and (item.lane, item.path.name) != (other.lane, other.path.name):
                        continue  # a different card that happens to have the same short name
                    self.bad(item.rel, f"is in two places: also {other.rel}" + " (finished)" * (other.place == "done"))

    def check_lists(self):
        for path, text in self.render().items():
            disk = read(path) if path.is_file() else ""
            if disk == text:
                continue
            listed = re.findall(r"\]\(([^)]+\.md)\)", disk.split(MARK)[-1])
            if path.name == "features.md":
                listed = [ref.strip() for feature in self.features.values() for ref in feature.get("Open work", "").split(",")]
            before = len(self.problems)
            for ref in filter(is_item_path, dict.fromkeys(listed)):
                target = self.find(ref)
                if not target:
                    self.bad(path.name, f"dead link: {ref}")
                elif target.place == "done":
                    self.bad(path.name, f"still lists {ref}, which is finished")
            if len(self.problems) == before:
                self.bad(path.name, "does not match the item files; run `tracking.py lists`")
        for path in sorted((self.work / "agent-reports").glob("merged-*.md")):
            self.bad(f"agent-reports/{path.name}", "the note taker has not finished this group of merges. Run "
                     "`scripts/overnight/take_notes.ps1 -Lane merge -RunDir D:\\dev\\DoomDaggerfall-loop`")
        for name, values in self.features.items():
            if values.get("Status") not in STATUSES:
                self.bad("features.md", f"{name} has no valid status")
            missing = [key for key in PLAYTEST if not values.get(key)]
            if missing:
                self.bad("features.md", f"{name} has no line for: {', '.join(missing)}")

    def merge_records(self):
        """The records finish wrote, oldest first."""
        reports = self.work / "agent-reports"
        return sorted([*reports.glob("merged-*.md"), *reports.glob("triaged/merged-*.md")], key=lambda path: path.name)

    def last_merged(self):
        """The integration commit the last record ends at, or None."""
        ends = [re.search(r"(?m)^To: (\w+)", read(path)) for path in self.merge_records()]
        return next((end[1] for end in reversed(ends) if end), None)

    def check_merges(self):
        """Work that reached integration over an hour ago without a finish."""
        since = self.last_merged()
        if not since:
            return
        log = subprocess.run(["git", "-C", str(self.links_also_in), "log", "--first-parent", "--format=%ct %h %s", f"{since}..integration",
                              "--", ".", *DOCS], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        late = [line.split(" ", 1)[1] for line in log.splitlines() if int(line.split(" ", 1)[0]) < time.time() - 3600]
        if late:
            self.bad("integration", f"{len(late)} merges or commits older than an hour were never finished. Run `tracking.py finish` with "
                     f"every card in them: {'; '.join(late[:5])}" + "; ..." * (len(late) > 5))

    def exists(self, ref, near):
        ref = ref.split("#")[0].replace("%20", " ")
        return not ref or any((base / ref).exists() for base in (near.parent, self.work, self.root, self.links_also_in)) or bool(self.find(ref))

    def is_merged(self, lane, unknown=False):
        """Whether integration has everything on the lane's branch. `unknown` is the answer if there is no such branch."""
        branch = f"refs/heads/overnight/{lane}"
        git = lambda *args: subprocess.run(["git", "-C", str(self.links_also_in), *args], capture_output=True).returncode
        if git("show-ref", "--verify", "--quiet", branch) != 0:
            return unknown
        return git("merge-base", "--is-ancestor", branch, "refs/heads/integration") == 0

    # ---- moving and closing ----

    def relocate(self, item, rel):
        """Moves the file and fixes the header lines of open items that name it."""
        new, old = self.work / rel, item.rel
        if new.exists():
            raise Refused(f"{rel} already exists")
        users = [(other, {key: [self.find(ref) is item for ref in other.many(key)] for key in REFS})
                 for other in self.at(*OPEN) if other is not item]
        new.parent.mkdir(parents=True, exist_ok=True)
        retry(lambda: os.rename(item.path, new))
        for other, hits in users:
            changes = {key: ", ".join(rel if hit else ref for hit, ref in zip(found, other.many(key)))
                       for key, found in hits.items() if any(found)}
            if changes:
                other.set(changes)
        self.load()
        return f"{old} -> {rel}"

    def close_item(self, item, how):
        if item.place == "done":
            return f"{item.rel} was already closed"
        item.set({"Feature": item.get("Feature") or "unknown", "Closed": f"{TODAY}, {how}"})
        folder = f"{item.rel.split('/')[0]}/{item.lane}/done" if item.lane else item.rel.split("/")[0] + ("/archive" if item.place == "refinement" else "/done")
        return self.relocate(item, f"{folder}/{item.path.name}")


def without_plan(text):
    return re.sub(rf"\n*{re.escape(PLAN_START)}\n.*?{re.escape(PLAN_END)}\n*", "\n\n", text, flags=re.S).rstrip("\n") + "\n"


def outside_code(text):
    fenced = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced:
            yield line


def is_item_path(ref):
    return "/" in ref and ref.strip().strip("`").split("/")[0] in (*FOLDERS, *LANES)


def links(text):
    """Links to local files: [text](path), and `work/....md` in backticks."""
    text = "\n".join(outside_code(text))
    found = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(
        r"`(work/(?:backlog|refinement|questions|oversights|queue|planning)/[^`\s*<{]+\.md)`", text)
    return [ref for ref in dict.fromkeys(found) if not re.match(r"[a-zA-Z][\w+.-]+:|#", ref)]


# ---- commands: each returns the lines to print ----

def finish(w, args):
    """Closes a group of merged cards and writes down what was merged, for the note taker (main starts it)."""
    named = list({card.rel: card for card in map(w.need, args.cards)}.values())
    cards = [card for card in named if card.place != "done"]
    out = [f"{card.rel} was already finished, so it was skipped" for card in named if card.place == "done"]
    for card in cards:
        if not card.lane:
            raise Refused(f"{card.rel} is not a card in work/queue/ or work/planning/, so it was not merged")
    ahead = sorted({card.lane for card in cards if not w.is_merged(card.lane, unknown=True)})
    if ahead and not args.force:
        raise Refused(f"integration does not have everything on overnight/{', overnight/'.join(ahead)}. Make sure the cards named are "
                      "merged (a squash, or a newer card on the branch, also looks like this), then add --force")
    closes = lambda card: [] if card.kind == "plan" else card.many("Closes")  # the card a plan wrote carries them on
    for card in cards:
        for ref in closes(card):
            target = w.find(ref)
            if not target or target.place in CARDS:
                raise Refused(f"{card.rel}: its Closes line names {ref}, which "
                              + ("is a card: finish or close that one itself" if target else "does not exist"))
    git = lambda *a: subprocess.run(["git", "-C", str(w.root), *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    reports = w.work / "agent-reports"
    since = args.since or w.last_merged()
    if not since:
        raise Refused("give the integration commit from before this group of merges: --since <commit>. Later groups start where this one ends")
    commits = [git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip() for ref in (since, "integration")]
    if not all(commits):
        raise Refused(f"git does not know {since if not commits[0] else 'the integration branch'}")
    span = "..".join(commits)
    log = git("log", "--first-parent", "--format=- %h %s", span).stdout
    unfiled = "".join(map(read, reports.glob("merged-*.md")))  # an earlier finish that was cut short
    if not cards and not log and not unfiled:
        raise Refused("nothing was merged since the last group")
    listed = [f"- `work/{card.rel.split('/')[0]}/{card.lane}/done/{card.path.name}`. Feature: {card.get('Feature') or 'unknown'}"
              + (". A planning item: it wrote a proposal and a card, nothing was built" if card.kind == "plan" else "") for card in cards]
    notes = git("diff", "--name-only", "--diff-filter=AM", span, "--", "work/notes").stdout.split()
    files = git("diff", "--stat=160", "--stat-count=150", span, "--", ":!work/notes").stdout
    # Written first: if this is cut short, the note taker still gets it, and the command can be run again.
    if log or any(line not in unfiled for line in listed):
        write(reports / f"merged-{time.strftime('%Y%m%d-%H%M%S')}.md",
              f"# Merged work\n\nFrom: {commits[0]}\nTo: {commits[1]}\n\n## Cards\n\n" + ("\n".join(listed) or "None.")
              + f"\n\n## Merges and commits\n\n{log or 'None.'}\n## Notes added or changed\n\n"
              + ("\n".join(f"- `{name}`" for name in notes) or "None.") + f"\n\n## Files changed\n\n```\n{files}```\n")
    for card in cards:
        out += [w.close_item(w.find(ref), f"by {card.path.name} in lane {card.lane}") for ref in closes(card)]
        out.append(w.close_item(w.find(card.rel), "merged"))
    return out


def take_notes(root, args):
    """Starts the note taker once for the whole group. Not under the lock: it takes minutes."""
    statuses = lambda: {name: values.get("Status") for name, values in Work(root).features.items()}
    before = statuses()
    command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "scripts/overnight/take_notes.ps1"),
               "-Lane", "merge", "-RunDir", str(args.run_dir or root.with_name(root.name + "-loop")),]
    for flag, value in (("-ClaudeExe", args.claude_exe), ("-ClaudePrefix", args.claude_prefix)):
        command += [flag, value] if value else []
    print("starting the note taker", flush=True)
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((done.stdout + done.stderr).strip())
    for name, status in statuses().items():
        if status != before.get(name):
            print(f"{name}: {before.get(name)} -> {status}" + (". Only the owner says that: change it back" if status == "done (owner)" else ""))
    print("Read what it changed (`git diff`), then commit it.")


def move(w, args):
    item, changes = w.need(args.item), {}
    # A planning item that is held stays in planning. Anything else that is held waits in work/queue/.
    plan = args.place == "planning" or (args.place == "held" and item.kind == "plan")
    if args.place in ("todo", "held", "planning"):
        if args.place == "planning" and not (item.place == "refinement" or item.kind == "plan"):
            raise Refused("only an item in refinement goes to planning")
        target = args.name or (f"{item.lane}/{item.path.name}" if item.lane else "")
        if not re.fullmatch(r"[\w-]+/\w+\.\w+\.[^/]+\.md", target):
            raise Refused("give the lane and file name: --as <lane>/<NN>.<model>.<name>.md")
        top = "planning" if plan else "queue"
        rel = f"{top}/{target.replace('/', '/held/')}" if args.place == "held" else f"{top}/{target}"
        changes = {"Held": None, **({"Approved": args.approved} if args.approved else {})}
        if args.place == "held":
            if not args.why:
                raise Refused("say what it is held for: --why \"...\"")
            changes["Held"] = args.why
        else:
            if not re.fullmatch(r"\d{4}-\d\d-\d\d", args.approved or item.get("Approved")):
                raise Refused(f"only the owner moves an item to {args.place}. Give the date they approved it: --approved YYYY-MM-DD")
            if item.get("Priority").lower() not in LEVELS or item.get("Priority").lower() == "unknown":
                raise Refused("the card has no known priority")
            if item.get("Feature") != "none" and not (item.many("Feature") and set(item.many("Feature")) <= set(w.features)):
                raise Refused("the card's Feature line must be a ### name in work/features.md, or none")
            if args.place == "todo" and not re.search(r"(?i)done when", without_plan(item.text)):
                raise Refused("the card has no \"Done when\"")
    else:
        rel = f"{args.place}/{item.path.name}"
        if item.lane:  # a card that stopped halfway
            if not args.why:
                raise Refused("say why it goes back: --why \"...\"")
            earlier = item.get("Sent back")  # it may name the branch with the first attempt
            changes = {"Sent back": f"{TODAY}, {args.why}" + (f" Before that: {earlier}" if earlier else ""), "Approved": None, "Held": None}
            rel = f"{args.place}/{item.lane}-{item.path.name.split('.')[0]}-{item.slug}.md"
    if rel != item.rel and (w.work / rel).exists():
        raise Refused(f"{rel} already exists")
    if changes:
        item.set({"Priority": item.get("Priority") or "unknown", "Feature": item.get("Feature") or "unknown", **changes})
    out = [w.relocate(item, rel) if rel != item.rel else f"{rel}: header updated"]
    moved = w.by_rel[rel]
    if plan or moved.planned:
        moved.set_plan(moved.get("Approved") if plan else None)
        out.append(f"{rel}: planning task {'added' if plan else 'taken out'}")
    return out


def close(w, args):
    items, out = [w.need(text) for text in args.items], []
    for item in items:
        if item.place == "question" and not args.why.startswith("dropped"):
            cited = re.search(r"gamedesign/decisions/[\w.-]+\.md", args.why)
            if not cited or not (w.root / cited.group()).is_file():
                raise Refused("record the answer first and name its gamedesign/decisions/ file in --why, or start --why with "
                              "\"dropped\" if the question needs no answer")
    for item in items:
        refs = item.many("Closes")
        out.append(w.close_item(w.find(item.rel), args.why))
        out += [f"still open: {ref}. Close it too if it should not get another card" for ref in refs
                if w.find(ref) and w.find(ref).place in OPEN]
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=Path(__file__).resolve().parents[2], help="checkout to work on (for tests)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("lists")
    commands.add_parser("check")
    p = commands.add_parser("move")
    p.add_argument("item")
    p.add_argument("place", choices=["backlog", "refinement", "planning", "todo", "held"])
    p.add_argument("--as", dest="name", help="<lane>/<NN>.<model>.<name>.md")
    p.add_argument("--approved", help="the date the owner approved the card")
    p.add_argument("--why", help="why it is held or sent back")
    p = commands.add_parser("finish")
    p.add_argument("cards", nargs="*", help="none if nothing in the group had a card")
    p.add_argument("--since", help="the integration commit before the group. Normally where the last group ended")
    p.add_argument("--force", action="store_true", help="the cards are merged although integration lacks commits on their lane branch")
    p.add_argument("--run-dir", help="where the note taker's log goes")
    p.add_argument("--claude-exe", help="for tests")
    p.add_argument("--claude-prefix", help="for tests")
    p = commands.add_parser("close")
    p.add_argument("items", nargs="+")
    p.add_argument("--why", required=True)
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    root = Path(args.root).resolve()
    try:
        if not (root / "work" / "queue").is_dir() or (root / ".git").is_file():  # .git is a file in a worktree
            raise Refused(f"{root} is not the main checkout. Run the script there")
        if MARK not in read(root / "work" / "todo.md"):
            raise Refused("the files have not been converted yet (scripts/tracking/cutover.py)")
        if args.command == "finish":
            with Lock(root / "work"):
                w = Work(root)
                print("\n".join(finish(w, args)))
                w.load()
                w.write_lists()
            take_notes(root, args)
        with Lock(root / "work"):
            w = Work(root)
            action = {"move": move, "close": close}.get(args.command)
            if action:
                print("\n".join(action(w, args)))
                w.load()
            if args.command != "check":
                print(w.write_lists())
                w.load()
            if args.command != "lists":
                problems, notes = w.check()
                if args.command == "check":
                    print("\n".join(problems + notes))
                print(f"check: {len(problems)} problems (work/tracking-check.md)")
                return 1 if problems and args.command == "check" else 0
        return 0
    except Refused as refusal:
        print(f"Refused: {refusal}.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
