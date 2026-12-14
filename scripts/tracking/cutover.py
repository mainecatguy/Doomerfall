"""One-time conversion of the live work/ files to the layout tracking.py uses.

  python scripts/tracking/cutover.py                 dry run: converts a temporary copy and reports. Changes nothing
  python scripts/tracking/cutover.py --apply         backs up work/, then converts it
  python scripts/tracking/cutover.py --undo BACKUP   puts the files from that backup back

Run it with no lane running. A second --apply does nothing; one that was cut short can be run again.
It does not judge whether old items are finished. Where the lists and the folders disagree, the file goes to an
"unsorted" folder beside it and is named in the report.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import tracking as t

FOLDERS = ["backlog", "refinement", "questions", "oversights", "queue"]
LISTS = ["todo.md", "backlog.md", "questions.md", "suspectedoversights.md", "features.md"]
LEVEL = r"extremely low|very low|medium-low|medium-high|very high|critical|urgent|high|medium|low"

QUESTIONS_HEAD = """# Open questions for the owner

One file per question in `work/questions/`, listed by feature. Questions that hold up a card come first.
How to write and close one: `work/product-owner.md`, "Questions". Questions on hold are in
[`questions-on-hold.md`](questions-on-hold.md); do not raise them."""

CONCERNS_HEAD = """# Suspected oversights

Bugs that agents reported and nobody has checked, one file each in `work/oversights/`. When the owner asks to go through
them, the product owner has the worst ones checked first (`work/product-owner.md`)."""

BACKLOG_HEAD = """# Backlog

Drafts waiting for approval, then work that needs owner input or depends on unfinished work. **Automated loops never take work from this index or `work/backlog/`.**

One line per file in `work/refinement/` and `work/backlog/`. Each backlog file starts with what the item is waiting on. To add an item, write its file (`work/product-owner.md`, "Writing cards") and run `python scripts/tracking/tracking.py lists`."""

TODO_INTRO = """# Todo

Work that is ready to do automatically, sorted highest to lowest priority (owner, 2026-12-02: always keep it sorted).
Every item is approved by the owner, needs no owner input, and depends only on finished work or earlier items. Anything
else stays in `work/backlog.md`. Merged work is recorded in `CHANGELOG.md`, not here. Items waiting on owner input go
to `work/refinement/`."""
# The saves made for people to play, and the features they plainly test.
SAVES = {"Gun Test": ["Guns as Daggerfall items", "Gun materials", "Ammo and ammo tiers", "Gun skill perks"],
         "Magic Test": ["Casting spells", "Spells against enemies"]}
TODO_RULES = [
    (r"- If an item turns out to need owner input, send it back.*?(?=\n- )",
     "- If an item turns out to need owner input, send it back (`python scripts/tracking/tracking.py move <card> refinement\n"
     "  --why \"...\"`) and continue with the next item that does not depend on it."),
    (r"- When an item is merged, remove it from this file\.",
     "- After each group of merges, run `python scripts/tracking/tracking.py finish <every card in it>` once."),
]


def entries(text):
    """Top-level list lines with their continuation lines joined: (heading, text)."""
    out, heading, open_entry = [], "", False
    for line in t.outside_code(text):
        bullet = re.match(r"(?:[-*]|\d+\w?\.)\s+(.*)$", line)
        if line.startswith("#"):
            heading, open_entry = line.lstrip("#").strip(), False
        elif bullet:
            out.append([heading, bullet.group(1)])
            open_entry = True
        elif open_entry and line.startswith(" ") and line.strip():
            out[-1][1] += " " + line.strip()
        else:
            open_entry = False
    return out


def level_in(text):
    """The priority a list line states, read as the project viewer reads it."""
    for pattern in (rf"(?<!not a )(?<!not )\b({LEVEL}) priority\b", rf"\*\*({LEVEL})\*\*", rf"\(({LEVEL})\)"):
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(1).lower()
    return ""


def level_of(item):
    """The priority stated at the top of an item's own file."""
    top = "\n".join(item.text.split("\n")[:15])
    match = re.search(rf"\b(?:priority|severity)\b[:*\s]+({LEVEL})\b", top, re.I)
    if not match and item.lane and re.search(r"(?i)\btop priority\b", top):
        return "urgent"
    return match.group(1).lower() if match else level_in(top)


class Conversion:
    def __init__(self, root, repo=None):
        self.w = t.Work(root)
        self.repo = repo or root
        self.old = {name: t.read(self.w.work / name) for name in LISTS}
        self.before = {item.rel: item.text for item in self.w.items}
        self.moves, self.placed, self.unplaced, self.notes = {}, {}, [], []
        self.unarchived = 0
        self.lists_to_features()

    def lists_to_features(self):
        """What features.md says: item file name -> features, and lane -> feature where only one claims it."""
        self.feature, lanes = {}, {}
        for name, values in self.w.features.items():
            for ref in values.get("Open work", "").split(","):
                item = self.w.find(ref) if t.is_item_path(ref.strip()) else None
                if item:
                    self.feature.setdefault(item.rel, []).append(name)
            for lane in values.get("Lanes", "").split(","):
                lanes.setdefault(lane.strip(), []).append(name)
        self.lane = {lane: names[0] for lane, names in lanes.items() if len(names) == 1}

    def header(self, item, **values):
        """Adds the header lines, unless an earlier run already did."""
        if item.get("Feature"):
            return
        names = self.feature.get(item.rel) or ([self.lane[item.lane]] if item.lane in self.lane else [])
        fields = {"Priority": level_of(item) or "unknown", "Feature": "; ".join(names) or "unknown", **values}
        item.set({key: value for key, value in fields.items() if value}, keep_time=True)

    def move(self, item, rel):
        if rel == item.rel:
            return
        new = self.w.work / rel
        new.parent.mkdir(parents=True, exist_ok=True)
        t.retry(lambda: shutil.move(item.path, new))
        self.moves[item.rel] = rel

    def aside(self, item, why):
        """The lists and the folder disagree about it, so nobody can say where it stands."""
        parts = item.rel.split("/")
        rel = f"queue/{item.lane}/unsorted/{parts[-1]}" if item.lane else f"{parts[0]}/unsorted/{parts[-1]}"
        self.move(item, rel)
        self.unplaced.append(f"{rel}: {why}")

    def cards(self):
        listed = {}
        for order, (heading, text) in enumerate(entries(self.old["todo.md"].split("\n## Ready", 1)[-1]), 1):
            ref = re.search(r"`([^`\s]+\.md)`", text)
            item = self.w.find(ref.group(1)) if ref else None
            if not item or not item.lane:
                self.unplaced.append(f"todo.md line without a card: {text[:120]}")
                continue
            listed[item.rel] = True
            approved = re.search(r"owner[^.:;]{0,12}?(\d{4}-\d\d-\d\d)", text)
            held = "/held/" in ref.group(1) or heading.startswith("Held")
            summary = re.sub(r"^.{0,60}?\(`[^`]+\.md`\)[:,]?\s*", "", text)
            summary = re.sub(r"^.{0,60}?\(`[^`]+\.md`, ", "(", summary)
            summary = re.sub(r"^approved by the owner, \d{4}-\d\d-\d\d, \*\*[\w ]+ priority\*\*:\s*", "", summary)
            self.header(item, Priority=level_in(text) or level_of(item) or "unknown", Order=order, Summary=summary,
                        Approved=approved.group(1) if approved else None)
            folder = "ran/" if item.place == "done" else "held/" if held else ""
            if item.place == "done":
                self.notes.append(f"{item.rel}: finished running but still on todo.md, so it is now waiting to be merged (ran/)")
            self.move(item, f"queue/{item.lane}/{folder}{item.path.name}")
        for item in self.w.at("todo", "held"):
            if item.rel not in listed:
                self.aside(item, f"was in queue/{item.lane}/{'held/' if item.place == 'held' else ''} but not on todo.md")
        for item in self.w.at("refinement"):
            held = re.search(r"(?m)^Held: (.+)$", item.text)
            self.header(item, Held=held and held.group(1))

    def backlog(self):
        index = {}
        for heading, text in entries(self.old["backlog.md"]):
            match = re.match(r"\[(.+?)\]\((backlog/[^)]+)\)[:.]?\s*(.*)$", text)
            if not match or match.group(2) not in self.w.by_rel:
                self.unplaced.append(f"backlog.md line without a file: {text[:120]}")
                continue
            title, rel, summary = match.groups()
            # A remark in the old title, such as "(on hold)", moves to the summary. A plain priority has its own line.
            for remark in re.findall(r"\(([^)]*)\)", title):
                if not re.fullmatch(rf"({LEVEL})( priority)?", remark.strip(), re.I) and remark not in self.w.by_rel[rel].title:
                    summary = f"({remark}) {summary}"
            if rel in index:
                index[rel]["Summary"] += f" Also listed under {heading}: {summary}"
            else:
                index[rel] = {"Summary": summary, "Section": heading, "Priority": level_in(text)}
        for item in self.w.at("backlog"):
            if item.rel in index:
                values = index[item.rel]
                self.header(item, **{**values, "Priority": values["Priority"] or level_of(item) or "unknown"})
            else:
                self.aside(item, "was in work/backlog/ but not in backlog.md")

    def concerns(self):
        index = {}
        for _, text in entries(self.old["suspectedoversights.md"]):
            match = re.match(rf"\*\*({LEVEL})\*\*\s+(.*?)\s*\[details\]\((oversights/[^)]+)\)\s*(.*)$", text, re.I)
            if match and match.group(3) in self.w.by_rel:
                title, _, verdict = match.group(2).partition(" Verdict: ")
                index[match.group(3)] = (match.group(1).lower(), title.rstrip("."), f"Verdict: {verdict} {match.group(4)}".strip())
            else:
                self.unplaced.append(f"suspectedoversights.md line without a file: {text[:120]}")
        plain = lambda text: re.sub(r"\W+", " ", text).strip().lower()
        archive = self.w.work / "oversights" / "archive.md"
        archive = t.read(archive) if archive.is_file() else ""
        archived = [plain(re.sub(r"^(L\d+|\*\*\w+\*\*)\s+", "", text)) for _, text in entries(archive)]
        for item in self.w.at("concern"):
            if item.rel in index:
                priority, title, verdict = index[item.rel]
                if not re.search(r"(?m)^# ", item.text):
                    t.write(item.path, f"# {title}\n\n{item.text.lstrip()}", keep_time=True)
                    item._text = None
                self.header(item, Priority=priority, Summary=verdict)
                continue
            heading = re.search(r"(?m)^# (.+)$", item.text)
            words = plain(heading.group(1) if heading else re.sub(r"^\W*(\[[^\]]*\]\s*)+", "", item.text))[:60]
            if item.path.stem in archive or (len(words) > 25 and any(line.startswith(words) for line in archived)):
                self.move(item, f"oversights/done/{item.path.name}")
            else:
                self.header(item)
                self.unarchived += 1

    def questions(self):
        for item in self.w.at("question"):
            if item.get("Feature"):
                continue
            text, below = item.text, []
            text = text.replace("**Situation.**", "**Why I'm asking.**")
            # The agent's leaning, where it looked, and pointers to its notes go below the line.
            for part in re.findall(r"(?m)^(?:\*\*(?:Why it matters|Lean|Leaning|Looked in)\.\*\*|Game designer notes:)(?:.+\n?)+", text):
                text = text.replace(part, "")
                below.append(part.strip())
            names = "; ".join(self.feature.get(item.rel, [])) or "unknown"
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            t.write(item.path, f"{text}\n\n---\n\nFeature: {names}\nHolds up: unknown\n\n"
                    + "\n\n".join(below) + "\n", keep_time=True)

    def heads(self):
        """The hand-written top of each list. The owner's words in the old files are kept, and todo's old status notes are not."""
        todo = re.split(r"\n## (?:Status|Ready)", self.old["todo.md"], maxsplit=1)[0]
        todo = TODO_INTRO + "\n\n## Rules" + todo.split("\n## Rules", 1)[-1]
        for pattern, new in TODO_RULES:
            todo, count = re.subn(pattern, lambda _: new, todo, flags=re.S)
            if not count:
                self.notes.append(f"todo.md: a rule was not found, so it was not updated: {pattern[:60]}")
        prose, heading = [], ""
        for line in self.old["backlog.md"].split("\n"):
            if line.startswith("## "):
                heading = line[3:].strip()
            elif heading and line.strip() and not re.match(r"\s|[-*] ", line):
                prose.append(f"**{heading}.** {line.strip()}")
        backlog = BACKLOG_HEAD + ("\n\n" + "\n\n".join(prose) if prose else "")
        for name, head in [("backlog.md", backlog), ("questions.md", QUESTIONS_HEAD),
                           ("suspectedoversights.md", CONCERNS_HEAD), ("todo.md", todo)]:  # todo.md last: it marks the end
            t.write(self.w.work / name, f"{head.rstrip()}\n\n{t.MARK}\n\n")

    def playtests(self):
        """The play-test lines of each feature, after its "Checked" line."""
        name, fenced, lines = None, False, []
        saves = {feature: save for save, features in SAVES.items() for feature in features}
        for line in self.old["features.md"].split("\n"):
            fenced ^= line.lstrip().startswith("```")
            if not fenced and line.startswith("#"):
                name = line[4:].strip() if line.startswith("### ") else None
            lines.append(line)
            if not fenced and name and line.startswith("- Checked:") and "Test save" not in self.w.features[name]:
                lines += [f"- {key}: {value}" for key, value in {**t.PLAYTEST, "Test save": saves.get(name, "none")}.items()]
        t.write(self.w.work / "features.md", "\n".join(lines))

    def baseline(self):
        """The first group of merges starts at the integration commit of today."""
        commit = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "--verify", "--quiet", "integration"],
                                capture_output=True, text=True).stdout.strip()
        if commit and not self.w.merge_records():
            t.write(self.w.work / "agent-reports" / "triaged" / f"merged-{time.strftime('%Y%m%d-%H%M%S')}.md",
                    f"# Start of the merge records\n\nTo: {commit}\n")

    def run(self):
        for step in (self.cards, self.backlog, self.concerns, self.questions, self.playtests, self.baseline):
            step()
        self.heads()
        self.w = t.Work(self.w.root)
        self.w.write_lists()
        self.w = t.Work(self.w.root)
        return self.report()

    def report(self):
        w = self.w
        folder = lambda rel: "/".join(p if p != rel.split("/")[1] or not rel.startswith("queue") else "*" for p in rel.split("/")[:-1])
        count = lambda rels: {name: sum(folder(rel) == name for rel in rels) for name in sorted(set(map(folder, rels)))}
        before, after = count(self.before), count(w.by_rel)
        out = ["Files by folder (before -> after):"]
        out += [f"  {name:28}{before.get(name, 0):5} -> {after.get(name, 0)}" for name in sorted({*before, *after})]
        out.append(f"  {'all':28}{sum(before.values()):5} -> {sum(after.values())}")

        lost = []
        for rel, text in self.before.items():
            item = w.by_rel.get(self.moves.get(rel, rel))
            have = set(item.text.split("\n")) if item else set()
            lines = [line for line in text.split("\n") if line.strip() and line not in have]
            if item and item.kind == "question":  # one part name changes, and nothing else
                words = lambda s: re.sub(r"\*\*(Situation|Why I'm asking)\.\*\*", "", s)
                lines = [line for line in lines if words(line) not in map(words, have)]
            if lines or not item:
                lost.append(f"{rel}: {lines[:2] if item else 'file missing'}")
        out.append(f"Text lost from any file: {'none' if not lost else ''}")
        out += [f"  {line}" for line in lost]

        listed = {name: len(re.findall(r"(?m)^(?:[-*]|\d+\w?\.) ", self.old[name].split("\n## Ready", 1)[-1])) for name in LISTS[:4]}
        now = {name: len(re.findall(r"(?m)^- ", t.read(w.work / name).split(t.MARK)[1])) for name in LISTS[:4]}
        out.append("Lines on the lists (before -> after): " + ", ".join(f"{name} {listed[name]} -> {now[name]}" for name in listed))
        undated = [item.rel for item in w.at("todo") if not item.get("Approved")]
        out.append(f"Cards on todo without an approval date, so lanes will skip them: {', '.join(undated) or 'none'}")
        out.append(f"\nNot placed, for the orchestrator or product owner to sort ({len(self.unplaced)}):")
        out += [f"  {line}" for line in sorted(self.unplaced)]
        out.append(f"\nWorth knowing ({len(self.notes)}):")
        out += [f"  {line}" for line in sorted(self.notes)]
        out.append(f"  {self.unarchived} concern files were on neither suspectedoversights.md nor the archive. They are on the list now.")
        old = [item.rel for item in w.at("done") if item.lane and item.rel in self.before]
        out.append(f"\nCards already in done/ were left alone and count as merged: {len(old)}.")
        recent = []
        for lane in sorted({rel.split("/")[1] for rel in old}):
            ahead = subprocess.run(["git", "-C", str(self.repo), "rev-list", "--count", f"integration..overnight/{lane}"],
                                   capture_output=True, text=True).stdout.strip()
            if ahead not in ("", "0"):
                recent.append(f"{lane} ({ahead})")
        out.append("Lanes whose branch has commits that are not in integration, so look whether their newest done/ card is really "
                   f"merged: {', '.join(recent) or 'none'}")
        return out


def lanes_running(work):
    out = []
    if (work / ".take-notes.lock").exists():
        out.append("a note taker is running (work/.take-notes.lock)")
    if not (work.parent / ".git").exists():  # a test copy: the real lanes do not use it
        return out
    command = ("Get-CimInstance Win32_Process -Filter \"Name='powershell.exe'\" | Where-Object { $_.CommandLine -match "
               "'-File\\s+\\S*(queue|run|overnight|take_notes)\\.ps1' } | ForEach-Object { $_.ProcessId }")
    found = subprocess.run(["powershell", "-NoProfile", "-Command", command], capture_output=True, text=True).stdout.split()
    return out + [f"a lane script is running (process {pid})" for pid in found]


def undo(root, backup):
    work, aside = root / "work", backup / f"replaced-{time.strftime('%Y%m%d-%H%M%S')}"
    if not (backup / "work" / "todo.md").is_file():
        sys.exit(f"{backup} is not a backup made by this script")
    aside.mkdir()
    for name in FOLDERS + LISTS:
        if (work / name).exists():
            shutil.move(work / name, aside / name)
        source = backup / "work" / name
        (shutil.copytree if source.is_dir() else shutil.copy2)(source, work / name)
    names = {path.name for path in (backup / "work").rglob("*.md")}
    new = [path.relative_to(aside).as_posix() for path in aside.rglob("*.md") if path.name not in names]
    print(f"The old files are back. The converted ones are in {aside}.")
    print("Made since the cutover, so only there now: " + (", ".join(new) or "nothing"))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--undo", type=Path, metavar="BACKUP")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--backup", type=Path, help="where backups go (default: <root>-tracking-backup beside the checkout)")
    parser.add_argument("--full", action="store_true", help="also list every problem the check finds")
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "work" / "queue").is_dir():
        sys.exit(f"{root} has no work/queue folder, so it is not the main checkout")
    running = lanes_running(root / "work")
    if running and (args.apply or args.undo):
        sys.exit("Not now: " + "; ".join(running))
    if args.undo:
        return undo(root, args.undo.resolve())
    if t.MARK in t.read(root / "work" / "todo.md"):
        return print("Already converted. Nothing to do.")

    if args.apply:
        backup = (args.backup or root.with_name(root.name + "-tracking-backup")) / time.strftime("%Y%m%d-%H%M%S")
        shutil.copytree(root / "work", backup / "work")
        print(f"Backup: {backup}\nTo undo: python scripts/tracking/cutover.py --undo \"{backup}\"\n")
        with t.Lock(root / "work"):
            finish_report(Conversion(root), args.full)
        return
    print("Dry run on a temporary copy. Nothing in the live files changes.\n")
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        for name in ("work", "gamedesign"):
            if (root / name).is_dir():
                shutil.copytree(root / name, temp / name)
        for path in root.glob("*.md"):
            shutil.copy2(path, temp)
        finish_report(Conversion(temp, repo=root), args.full)


def finish_report(conversion, full):
    print("\n".join(conversion.run()))
    w = conversion.w
    w.links_also_in = conversion.repo
    problems, notes = w.check()
    kinds = {}
    for problem in problems:
        kind = re.sub(r"^`[^`]*`: ", "", problem)
        kind = re.split(r" names |: |\"", kind)[0]
        kinds[kind] = kinds.get(kind, 0) + 1
    print(f"\nThe first check finds {len(problems)} problems:")
    print("\n".join(f"  {count} x {kind}" for kind, count in sorted(kinds.items(), key=lambda kv: -kv[1])))
    print("\n".join(f"  {note}" for note in notes))
    if full:
        print("\n".join(problems))


if __name__ == "__main__":
    main()
