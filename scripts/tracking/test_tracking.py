"""Tests the tracking scripts on a throwaway checkout. Never touches this one and never starts a real agent.

  python scripts/tracking/test_tracking.py                                   small made-up files
  python scripts/tracking/test_tracking.py --copy-of D:/dev/DoomDaggerfall   a full copy of real work files
  ... --viewer D:/dev/project-viewer                                         also reads the result with the project viewer

With --copy-of, files that were already converted are fine: the conversion part is then skipped.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODAY = date.today().isoformat()
fails = []


def check(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"\n     {detail}" if not ok and detail else ""))
    if not ok:
        fails.append(name)


def put(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def old_files(root):
    """A little of everything in the layout from before the conversion."""
    put(root, "CHANGELOG.md", "# Changelog\n\n## 2026-01-01\n\n- Older work.\n")
    put(root, "gamedesign/decisions/20260101-a.md", "# A decision\n")
    put(root, "gamedesign/decisions.md", "- 2026-01-01 **Owner** [a]: yes ([details](decisions/20260101-a.md))\n")
    put(root, "work/features.md", "# Features\n\n## Format\n\n```\n### Example\n- Open work: none\n```\n\n## Town\n- Icon: x\n\n" + "".join(
        f"### {name}\n- Icon: x\n- Status: started\n- Works: Some.\n- Missing: Some.\n- Open work: {work}\n- Lanes: {lane}\n- Checked: 2026-01-01\n\n"
        for name, work, lane in [("Shops, big", "backlog/shelves.md, future-ideas.md", "shop"), ("Doors", "questions/20260101-doors.md", "door")]))
    put(root, "work/future-ideas.md", "# Future\n\n- **X:** y\n")
    put(root, "work/todo.md", "# Todo\n\nIntro.\n\n## Rules\n\n- If an item turns out to need owner input, send it back by hand.\n"
        "- When an item is merged, remove it from this file.\n\n## Status\n\n- The owner's status note.\n\n## Ready\n\n"
        "1. Shelves (`queue/shop/01.opus.shelves.md`): approved by the owner, 2026-01-02, **high priority**: better\n   shelves.\n\n"
        "## Held\n\n- Signs (`queue/shop/held/02.opus.signs.md`): low priority. Waits.\n")
    put(root, "work/queue/shop/01.opus.shelves.md", "# Better shelves\n\nText.\n\nDone when: shelves.\n")
    put(root, "work/queue/shop/held/02.opus.signs.md", "# Signs\n\nDone when: signs.\n")
    put(root, "work/queue/shop/03.opus.stray.md", "# Stray card\n\nDone when: x.\n")
    put(root, "work/queue/door/done/01.opus.old.md", "# Old card\n")
    put(root, "work/refinement/draft.md", "# A draft\n\nText.\n")
    put(root, "work/backlog.md", "# Backlog\n\nIntro.\n\n## MVP\n\nProse kept (owner, 2026-01-01).\n\n"
        "- [Shelves](backlog/shelves.md): More shelves,\n  many. **low**\n- [Lamps (on hold)](backlog/lamps.md): Lamps.\n")
    put(root, "work/backlog/shelves.md", "# Shelves\n\nWaiting.\n")
    put(root, "work/backlog/lamps.md", "# Lamps\n\nWaiting.\n")
    put(root, "work/backlog/unlisted.md", "# Unlisted\n\nText.\n")
    put(root, "work/questions.md", "# Questions\n\n- Doors [x]: [file](questions/20260101-doors.md)\n")
    put(root, "work/questions/20260101-doors.md", "# Doors\n\n**Situation.** They open.\n\n**Why it matters.** Walking.\n\n"
        "**Lean.** Keep.\n\n**Looked in.** decisions.md.\n")
    put(root, "work/suspectedoversights.md", "# Suspected oversights\n\n- **high** Till breaks. Verdict: needs a fix card. [details](oversights/20260101-till.md)\n")
    put(root, "work/oversights/20260101-till.md", "# Till breaks\n\nText.\n")
    put(root, "work/oversights/20260101-gone.md", "# The door that was fixed long ago and forgotten\n\nText.\n")
    put(root, "work/oversights/archive.md", "# Archive\n\n- The door that was fixed long ago and forgotten: fixed.\n")


def run(root, script, *args, env_root=True):
    args = [sys.executable, str(HERE / script), *(["--root", str(root)] if env_root else []), *map(str, args)]
    done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


def everything(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in (root / "work").rglob("*") if p.is_file() and not p.name.startswith(".")}


def viewer(folder, root):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(folder))
    import reader
    settings = json.loads((Path(folder) / "settings.json").read_text(encoding="utf-8"))
    settings["root"] = str(root)
    project = reader.Project(settings)
    sections = {s["key"]: s for s in project.open_work()}
    project.features()
    return {key: len(s["items"]) for key, s in sections.items()}, project.problems


def convert(root, temp, view):
    before = everything(root)
    code, out = run(root, "cutover.py")
    check("dry run works and changes nothing", code == 0 and everything(root) == before, out[-600:])
    check("nothing is lost in the dry run", "Text lost from any file: none" in out, out[-900:])
    if view:
        old, problems = viewer(view, root)
        print(f"     viewer before: {old}, {len(problems)} problems")
    code, out = run(root, "cutover.py", "--apply", "--backup", temp / "backup")
    check("apply works", code == 0 and "Text lost from any file: none" in out, out[-900:])
    after = everything(root)
    names = lambda files: sorted(name.split("/")[-1] for name in files if name.endswith(".md"))
    check("every file is still there", set(names(before)) <= set(names(after)))
    code, out = run(root, "cutover.py", "--apply", "--backup", temp / "backup")
    check("a second run changes nothing", "Already converted" in out and everything(root) == after, out[-600:])
    check("the lists are up to date after it", "no changes" in run(root, "tracking.py", "lists")[1])
    backup = next((temp / "backup").iterdir())
    code, out = run(root, "cutover.py", "--undo", backup)
    left = {k: v for k, v in everything(root).items() if k != "work/tracking-check.md"}
    check("undo brings back every file exactly", code == 0 and left == before, out[-600:])
    run(root, "cutover.py", "--apply", "--backup", temp / "backup2")


def checkout(root):
    """Scripts, git and a stand-in claude, as the main checkout has them."""
    scripts = root / "scripts"
    shutil.copytree(HERE, scripts / "tracking", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(HERE.parent / "overnight", scripts / "overnight", ignore=shutil.ignore_patterns("evals", "__pycache__"))
    put(scripts, "overnight/run.ps1", "param([string]$GoalFile, [Parameter(ValueFromRemainingArguments)]$rest)\nexit 0\n")
    put(root, "fake_claude.py", """import json, re, sys
from pathlib import Path
text = sys.stdin.buffer.read().decode("utf-8")
out = {"total_cost_usd": 0, "result": "take-notes: fake"}
inbox = re.search(r"- Inbox: `([^`]+)`", text)
if inbox:  # the note taker
    reports = Path(inbox.group(1))
    for batch in reports.glob("merged-*.md"):
        with open(reports.parents[1] / "CHANGELOG.md", "a", encoding="utf-8") as log:
            log.write("- Fake line for " + ", ".join(re.findall(r"done/([^`]+)`", batch.read_text(encoding="utf-8"))) + "\\n")
        features = reports.parent / "features.md"
        features.write_text(re.sub(r"(?m)^- Status: started$", "- Status: playable", features.read_text(encoding="utf-8")), encoding="utf-8", newline="\\n")
        batch.rename(reports / "triaged" / batch.name)
elif "## Checker 1" in text:  # corrects what the checkers found
    changelog = Path(re.search(r"The paths are under `([^`]+)`", text).group(1)) / "CHANGELOG.md"
    changelog.write_text(changelog.read_text(encoding="utf-8").replace("Fake line", "Corrected line"), encoding="utf-8", newline="\\n")
    out["result"] = "FIXED: " + str(text.count("WRONG: fake")) + " reports"
elif "You are checking records" in text:  # a checker. The second one fails when the test asks for it
    if "high" in sys.argv and Path(__file__).with_name("fail_checker").exists():
        sys.exit(1)
    written = Path(re.search(r"What was written: `([^`]+)`", text).group(1)).read_text(encoding="utf-8")
    out["result"] = "- WRONG: fake" if "+- Fake line" in written else "No mistakes found."
print(json.dumps(out))
""")
    git = lambda *args, **more: subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True, **more)
    git("init", "-q", "-b", "integration")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    git("add", "CHANGELOG.md")
    git("commit", "-q", "-m", "base")
    git("branch", "main")
    return git


def flow(root, git):
    """The card's own test: a draft goes to merged, and everything tied to it closes."""
    tool = lambda *args: run(root, "tracking.py", *args)
    work = root / "work"
    text = lambda rel: (work / rel).read_text(encoding="utf-8")
    feature = re.search(r"(?m)^### (.+)$", text("features.md").split("\n```\n", 2)[-1]).group(1)
    head = f"Priority: medium\nFeature: {feature}\n"
    put(work, "backlog/test-lanterns.md", f"# Test lanterns\n\n{head}Section: MVP\n\nWaits on oil.\n")
    put(work, "oversights/20260102-test-lantern-crash.md", f"# Test lantern crash\n\n{head}\nIt crashes.\n")
    put(work, "refinement/test-lantern-card.md", f"# Test lantern card\n\n{head}"
        "Closes: backlog/test-lanterns.md, oversights/20260102-test-lantern-crash.md\n\nLanterns.\n\nDone when: they glow.\n")
    put(work, "refinement/test-on-hold.md", f"# Test on hold\n\nPriority: urgent\nFeature: {feature}\nHeld: waits for the owner\n\nText.\n")
    tool("lists")
    drafts = text("backlog.md").split("## Waiting for your approval")[-1].split("\n## ")[0]
    check("drafts head the backlog, those on hold last", -1 < drafts.find("test-lantern-card") < drafts.find("test-on-hold")
          and "on hold: waits for the owner" in drafts, drafts)
    (work / "refinement/test-on-hold.md").unlink()
    check("a covered concern shows under its card", "A card will fix these" in text("suspectedoversights.md")
          and "Waiting for a card to be merged" in text("backlog.md"))
    name = "testlane/01.opus.test-lantern-card.md"
    code, out = tool("move", "test-lantern-card.md", "todo", "--as", name)
    check("a card without the owner's approval is refused", code == 2 and "only the owner" in out, out)
    code, out = tool("move", "test-lantern-card.md", "todo", "--as", name, "--approved", TODAY)
    check("an approved card lands on the todo list", code == 0 and f"queue/{name}" in text("todo.md"), out)
    ran = work / "queue/testlane/ran/01.opus.test-lantern-card.md"
    ran.parent.mkdir()
    (work / "queue" / name).rename(ran)  # what queue.ps1 does after a verified run
    put(work, "questions/20260102-test-lantern-color.md", "# Test lantern color\n\nWhat color should lanterns be?\n\n**Why I'm asking.** They are yellow.\n\n"
        f"---\n\nFeature: {feature}\nHolds up: nothing\nFrom: {name}\n\nLooked in hp.md.\n")
    tool("lists")
    check("a finished run waits for its merge", "waiting to be merged" in text("todo.md"))
    put(work, "queue/testlane/ran/02.opus.test-second-card.md", f"# Second\n\n{head}\nDone when: x.\n")
    base = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    put(root, "work/notes/29990101-lanterns.md", "# Lantern notes\n")
    git("add", "-f", "work/notes/29990101-lanterns.md")
    git("commit", "-q", "-m", "Merge testlane 01 and 02")
    fake = ("--run-dir", root.with_name("rundir"), "--claude-exe", sys.executable, "--claude-prefix", (root / "fake_claude.py").as_posix())
    code, out = tool("finish", ran.name, *fake)
    check("the first finish asks where the group starts", code == 2 and "--since" in out and ran.is_file(), out)
    code, out = tool("finish", ran.name, "no-such-card.md", "--since", base, *fake)
    check("one bad card and nothing is closed", code == 2 and ran.is_file(), out)
    code, out = tool("finish", ran.name, "02.opus.test-second-card.md", "--since", base, *fake)
    check("finish closes a group of cards", code == 0 and (work / "queue/testlane/done/02.opus.test-second-card.md").is_file(), out)
    batches = list((work / "agent-reports/triaged").glob("merged-*.md"))
    batch = batches[-1].read_text(encoding="utf-8") if batches else ""
    check("the note taker ran once, on what was merged", len(batches) == 1 and all(x in batch for x in (
        "done/01.opus.test-lantern-card.md", "done/02.opus.test-second-card.md", "Merge testlane 01 and 02", "work/notes/29990101-lanterns.md")), out + batch)
    check("two checkers read what was written and their findings were corrected", "FIXED: 2 reports" in out, out)
    check("finish reports a changed status", "started -> playable" in out or "Status: started" not in text("features.md"), out)
    code, out = tool("finish", *fake)
    check("the next group starts where the last one ended", code == 2 and "nothing was merged" in out, out)
    for rel in ("queue/testlane/done/01.opus.test-lantern-card.md", "backlog/done/test-lanterns.md", "oversights/done/20260102-test-lantern-crash.md"):
        check(f"closed: {rel}", (work / rel).is_file() and f"Closed: {TODAY}" in text(rel))
    check("no list names them any more", not any("test-lantern-card" in text(n) or "test-lanterns" in text(n) or "lantern-crash" in text(n)
                                                 for n in ("todo.md", "backlog.md", "suspectedoversights.md", "features.md")))
    check("the note taker could write the changelog", "Corrected line for 01.opus.test-lantern-card.md, 02.opus" in (root / "CHANGELOG.md").read_text(encoding="utf-8"))
    put(root, "fail_checker", "")
    put(work, "agent-reports/merged-29990101-000000.md", "# Merged work\n\n- `work/queue/testlane/done/03.opus.test-third-card.md`\n")
    done = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "scripts/overnight/take_notes.ps1"),
                           "-Lane", "merge", "-RunDir", str(fake[1]), "-ClaudeExe", sys.executable, "-ClaudePrefix", fake[5]],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("a failed checker is reported and the other one still counts", "NOT CHECKED by 1 of 2" in done.stdout
          and "FIXED: 1 reports" in done.stdout, done.stdout + done.stderr)
    check("the note taker leaves no lock or copies behind", not (work / ".take-notes.lock").exists()
          and not list(fake[1].glob("take-notes/*-records")))
    check("the leftover question stays listed", "Test lantern color (no card waiting)" in text("questions.md"))
    code, out = tool("close", "20260102-test-lantern-color.md", "--why", "yellow")
    check("an answer must be recorded as a decision first", code == 2 and "decisions" in out, out)
    decision = next((root / "gamedesign/decisions").glob("*.md")).name
    code, out = tool("close", "20260102-test-lantern-color.md", "--why", f"fine as it is, gamedesign/decisions/{decision}")
    check("an answered question closes", code == 0 and "lantern color" not in text("questions.md"), out)

    put(work, "queue/testlane/02.opus.test-stuck.md", f"# Test stuck\n\n{head}Approved: {TODAY}\n\nDone when: x.\n")
    code, out = tool("move", "02.opus.test-stuck.md", "refinement", "--why", "needs a number, branch overnight/testlane")
    back = work / "refinement/testlane-02-test-stuck.md"
    check("a card that stopped goes back to refinement", code == 0 and "Sent back:" in back.read_text() and "Approved:" not in back.read_text(), out)
    code, out = tool("move", back.name, "todo", "--as", "testlane/04.opus.test-stuck.md", "--approved", TODAY)
    again = work / "queue/testlane/04.opus.test-stuck.md"
    check("approved again, it still names the earlier work", code == 0 and "branch overnight/testlane" in again.read_text(), out)
    code, out = tool("move", again.name, "refinement", "--why", "second stop")
    check("a second stop keeps the first reason", "second stop Before that:" in (work / "refinement/testlane-04-test-stuck.md").read_text(), out)
    tool("close", "testlane-04-test-stuck.md", "--why", "test over")


def planning(root, git):
    """A refinement item goes to planning, its worker writes a proposal and a card, and the card comes back for review."""
    tool = lambda *args: run(root, "tracking.py", *args)
    work = root / "work"
    text = lambda rel: (work / rel).read_text(encoding="utf-8")
    head = "Priority: high\nFeature: none\n"
    put(work, "backlog/test-plan-wish.md", f"# Test plan wish\n\n{head}Section: MVP\n\nSomeday.\n")
    put(work, "refinement/test-plan-bridges.md", f"# Test plan bridges\n\n{head}Closes: backlog/test-plan-wish.md\n\n"
        "Bridges over rivers.\n\nOwner's words: \"bridges\"\n")
    name = "testplan/01.opus.test-plan-bridges.md"
    code, out = tool("move", "test-plan-bridges.md", "planning", "--as", name)
    check("planning needs the owner's approval", code == 2 and "only the owner" in out, out)
    code, out = tool("move", "test-plan-bridges.md", "planning", "--as", name, "--approved", TODAY)
    plan = work / "planning" / name
    check("an item without a Done when can go to planning", code == 0 and plan.is_file(), out)
    body = plan.read_text(encoding="utf-8")
    check("its file starts with the planning task, then the item", body.index("Approved:") < body.index("## Planning task")
          < body.index("Bridges over rivers") and "work/proposals/test-plan-bridges.md" in body, body)
    check("it is on the todo list, marked as planning", f"planning/{name}" in text("todo.md") and "**planning**" in text("todo.md"), text("todo.md"))
    check("a fresh planning item makes no problems", "test-plan" not in tool("check")[1], tool("check")[1])
    code, out = tool("move", plan.name, "held", "--why", "waits")
    held = work / "planning/testplan/held/01.opus.test-plan-bridges.md"
    check("a held planning item stays in planning", code == 0 and held.is_file() and "## Planning task" in held.read_text(encoding="utf-8"), out)
    tool("move", held.name, "planning")
    ran = work / "planning/testplan/ran/01.opus.test-plan-bridges.md"
    ran.parent.mkdir(parents=True)
    plan.rename(ran)  # what queue.ps1 does after a verified run
    # What the planning worker writes.
    put(work, "proposals/test-plan-bridges.md", "# Proposal: bridges\n\nBuild them in the bridge code.\n")
    put(work, "refinement/test-plan-bridges.md", f"# Test plan bridges\n\n{head}Closes: backlog/test-plan-wish.md\n"
        "Proposal: work/proposals/test-plan-bridges.md\n\nBridges over rivers.\n\nOwner's words: \"bridges\"\n\nDone when: a bridge.\n")
    tool("lists")
    check("the plan and the card it wrote are not one item in two places", "test-plan-bridges.md`: is in two places" not in tool("check")[1], tool("check")[1])
    git("add", "-A", "work")
    git("commit", "-q", "-m", "Merge testplan 01")
    fake = ("--run-dir", root.with_name("rundir"), "--claude-exe", sys.executable, "--claude-prefix", (root / "fake_claude.py").as_posix())
    code, out = tool("finish", ran.name, *fake)
    check("finish closes the planning item", code == 0 and (work / "planning/testplan/done" / ran.name).is_file(), out)
    check("but not what it closes: the card it wrote does that", (work / "backlog/test-plan-wish.md").is_file(), out)
    drafts = text("backlog.md").split("## Waiting for your approval")[-1].split("\n## ")[0]
    check("the card is back with the owner, with its proposal", "refinement/test-plan-bridges.md" in drafts
          and "[proposal](proposals/test-plan-bridges.md)" in drafts, drafts)
    check("nothing is wrong after the finish", "test-plan" not in tool("check")[1], tool("check")[1])
    (work / "proposals/test-plan-bridges.md").unlink()
    check("check finds: a dead Proposal line", "Proposal names" in tool("check")[1])
    put(work, "proposals/test-plan-bridges.md", "# Proposal\n")

    code, out = tool("move", "test-plan-bridges.md", "todo", "--as", "testplan/02.opus.test-plan-bridges.md", "--approved", TODAY)
    check("the planned card can then go to todo", code == 0 and (work / "queue/testplan/02.opus.test-plan-bridges.md").is_file(), out)
    put(work, "refinement/test-plan-stuck.md", f"# Test plan stuck\n\n{head}\nText.\n")
    tool("move", "test-plan-stuck.md", "planning", "--as", "testplan/03.opus.test-plan-stuck.md", "--approved", TODAY)
    code, out = tool("move", "03.opus.test-plan-stuck.md", "refinement", "--why", "needs the owner")
    back = work / "refinement/testplan-03-test-plan-stuck.md"
    check("a planning item sent back loses its planning task", code == 0 and back.is_file()
          and "Planning task" not in back.read_text(encoding="utf-8") and "Sent back:" in back.read_text(encoding="utf-8"), out)
    tool("move", back.name, "planning", "--as", "testplan/04.opus.test-plan-stuck.md", "--approved", TODAY)
    code, out = tool("move", "04.opus.test-plan-stuck.md", "todo", "--as", "testplan/05.opus.test-plan-stuck.md")
    check("a planning item without a Done when cannot skip to todo", code == 2 and "Done when" in out, out)
    put(work, "backlog/test-plan-early.md", f"# Early\n\n{head}\nText.\n")
    code, out = tool("move", "test-plan-early.md", "planning", "--as", "testplan/06.opus.test-plan-early.md", "--approved", TODAY)
    check("only refinement items go to planning", code == 2 and "refinement" in out, out)
    for item in ("04.opus.test-plan-stuck.md", "02.opus.test-plan-bridges.md", "test-plan-early.md", "test-plan-wish.md"):
        tool("close", item, "--why", "test over")
    check("the planning test leaves no problems", "test-plan" not in tool("check")[1], tool("check")[1])


def merges(root, git):
    """A merge nobody finished, a lane that is not merged, and a finish that was cut short."""
    work, head = root / "work", f"Priority: low\nFeature: none\nApproved: {TODAY}\n"
    tool = lambda *args: run(root, "tracking.py", *args)
    fake = ("--run-dir", root.with_name("rundir"), "--claude-exe", sys.executable, "--claude-prefix", (root / "fake_claude.py").as_posix())

    def commit(rel, message, when):
        put(root, rel, message)
        git("add", "-f", rel)
        git("commit", "-q", "-m", message, env={**os.environ, "GIT_COMMITTER_DATE": when})
    old, quiet = "2099-01-01T00:00:00", lambda: "never finished" not in tool("check")[1]
    commit("work/notes/29990102-x.md", "Only notes", "2020-01-01T00:00:00")
    commit("CHANGELOG.md", "Only a document", "2020-01-01T00:00:00")
    check("documents and tracking files need no finish", quiet())
    commit("code.cs", "Fresh merge", old)
    check("a merge from the last hour is not reported yet", quiet())
    git("checkout", "-q", "-b", "overnight/testmerge")
    commit("code.cs", "Lane work", "2020-01-01T00:00:00")
    git("checkout", "-q", "integration")
    git("merge", "-q", "--no-ff", "-m", "Merge testmerge 01", "overnight/testmerge", env={**os.environ, "GIT_COMMITTER_DATE": "2020-01-01T00:00:00"})
    out = tool("check")[1]
    check("a merge older than an hour without a finish is reported", "1 merges or commits" in out and "Merge testmerge 01" in out, out)

    for n in ("01", "02"):
        put(work, f"queue/testmerge/ran/{n}.opus.test-merge-{n}.md", f"# Merge {n}\n\n{head}\nDone when: x.\n")
    names = [f"{n}.opus.test-merge-{n}.md" for n in ("01", "02")]
    git("checkout", "-q", "overnight/testmerge")
    commit("other.cs", "Newer lane work", "2020-01-01T00:00:00")
    git("checkout", "-q", "integration")
    code, out = tool("finish", names[0], *fake)
    check("finish refuses a card whose lane is not merged", code == 2 and "--force" in out and (work / "queue/testmerge/ran" / names[0]).is_file(), out)
    code, out = tool("finish", names[0], "--force", *fake)
    check("--force finishes it", code == 0 and (work / "queue/testmerge/done" / names[0]).is_file() and quiet(), out)

    # Cut short after writing the record: only the first card was closed and the note taker never ran.
    tip = subprocess.run(["git", "-C", str(root), "rev-parse", "integration"], capture_output=True, text=True).stdout.strip()
    record = put(work, "agent-reports/merged-29980101-000000.md", f"# Merged work\n\nFrom: {tip}\nTo: {tip}\n\n## Cards\n\n"
                 + "".join(f"- `work/queue/testmerge/done/{name}`. Feature: none\n" for name in names))
    notes = lambda lane: subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "scripts/overnight/take_notes.ps1"),
                                         "-Lane", lane, "-RunDir", str(fake[1]), "-ClaudeExe", sys.executable, "-ClaudePrefix", fake[5]],
                                        capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    check("a lane's note taker leaves a merge group alone", "no reports to file" in notes("testq") and record.is_file())
    report = put(work, "agent-reports/29980101-000000-r1-testq.md", "# Report\n\n- [x] [harness] Text.\n")
    out = notes("testq")
    prompt = max((fake[1] / "take-notes").glob("*-testq-*.log.in"), key=lambda p: p.stat().st_mtime).read_text(encoding="utf-8")
    check("and is told so when it has reports to file", "another run handles it" in prompt and "{{" not in prompt, out)
    report.unlink()
    code, out = tool("finish", *names, "--force", *fake)
    check("a finish that was cut short can be run again", code == 0 and "already finished, so it was skipped" in out and not record.exists()
          and (work / "queue/testmerge/done" / names[1]).is_file() and not list((work / "agent-reports").glob("merged-*.md")), out)


def planted(root):
    """One example of each problem. The check has to report each, and nothing new once they are gone."""
    work, good = root / "work", "Priority: low\nFeature: none\n"
    count = lambda: run(root, "tracking.py", "check")[1]
    clean = count()
    question = "# Planted\n\nAsk?\n\n**Why I'm asking.** A.\n\n---\n\nFeature: none\n"
    cases = [
        ("dead link", "backlog/planted-link.md", f"# P\n\n{good}\nSee [x](../nowhere/gone.md).\n", "planted-link.md`: dead link: ../nowhere/gone.md"),
        ("dead Closes line", "refinement/planted-closes.md", f"# P\n\n{good}Closes: backlog/gone.md\n", "planted-closes.md`: dead link: Closes"),
        ("no priority", "backlog/planted-priority.md", "# P\n\nFeature: none\n\nText.\n", "planted-priority.md`: has no priority"),
        ("no feature", "backlog/planted-feature.md", "# P\n\nText.\n", "planted-feature.md`: has no feature"),
        ("unknown feature name", "backlog/planted-name.md", "# P\n\nPriority: low\nFeature: Nonsense\n", "\"Nonsense\" is not in work/features.md"),
        ("item in two places", "refinement/planted-link.md", f"# P\n\n{good}", "is in two places"),
        ("unapproved card in a lane", "queue/testlane/09.opus.planted-lane.md", f"# P\n\n{good}", "without the owner's approval"),
        ("question without its parts", "questions/20260103-planted-q.md", f"# P\n\nAsk?\n\n---\n\n{good}Holds up: nothing\n", "planted-q.md`: has no part called: Why I'm asking"),
        ("question with file names on top", "questions/20260103-planted-r.md", question.replace("A.", "See hp.md.") + "Holds up: nothing\n", "above the line"),
        ("question that does not say what it holds up", "questions/20260103-planted-s.md", question, "does not say whether a card"),
    ]
    for _, rel, body, _ in cases:
        put(work, rel, body)
    run(root, "tracking.py", "lists")
    out = count()
    for name, _, _, expected in cases:
        check(f"check finds: {name}", expected in out, out[-1500:])
    for _, rel, _, _ in cases:
        (work / rel).unlink()
    run(root, "tracking.py", "lists")

    todo = work / "todo.md"
    kept = todo.read_text(encoding="utf-8")
    closed = next(work.glob("queue/*/done/*.md")).relative_to(work).as_posix()
    todo.write_text(kept + f"\n- [Finished]({closed}): x\n", encoding="utf-8", newline="\n")
    check("check finds: finished card still listed", f"todo.md`: still lists {closed}" in count())
    todo.write_text(kept + "\nA note by hand.\n", encoding="utf-8", newline="\n")
    check("check finds: list edited by hand", "todo.md`: does not match" in count())
    run(root, "tracking.py", "lists")
    check("lists repairs it, and nothing new is left", count() == clean)


def together(root):
    """Commands from several sessions at once: each must land."""
    work = root / "work"
    for n in range(8):
        put(work, f"backlog/test-many-{n}.md", f"# Many {n}\n\nPriority: low\nFeature: none\n\nText.\n")
    running = [subprocess.Popen([sys.executable, str(HERE / "tracking.py"), "--root", str(root), "close", f"test-many-{n}.md", "--why", "test"],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for n in range(8)]
    codes = [p.wait() for p in running if p.communicate() is not None]
    check("eight commands at once all land", codes == [0] * 8 and len(list((work / "backlog/done").glob("test-many-*.md"))) == 8
          and "test-many" not in (work / "backlog.md").read_text(encoding="utf-8"), str(codes))


def lane(root):
    """queue.ps1 with a stand-in for run.ps1 and for claude: a verified card moves to ran/, and one without approval does not run."""
    scripts, work = root / "scripts", root / "work"
    head = f"Priority: high\nFeature: none\nApproved: {TODAY}\n"
    put(work, "queue/testq/01.opus.test-lane.md", f"# Test lane\n\n{head}\nDone when: x.\n")
    put(work, "queue/testq/02.opus.test-unapproved.md", "# Not approved\n\nPriority: high\nFeature: none\n\nDone when: x.\n")
    done = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(scripts / "overnight/queue.ps1"), "-Lane", "testq",
                           "-GoalDir", str(work / "queue/testq"), "-RunDir", str(root / "rundir"), "-ClaudeExe", sys.executable,
                           "-ClaudePrefix", str(root / "fake_claude.py").replace("\\", "/")], capture_output=True, text=True, timeout=300)
    out = done.stdout + done.stderr
    check("a lane moves its verified card to ran/ and lists it there", (work / "queue/testq/ran/01.opus.test-lane.md").is_file()
          and "queue/testq/ran/01.opus.test-lane.md" in (work / "todo.md").read_text(encoding="utf-8"), out[-1500:])
    check("a lane skips a card without approval", (work / "queue/testq/02.opus.test-unapproved.md").is_file() and "no Approved line" in out, out[-1500:])
    check("the lane ends with the check", "tracking: lists remade" in out and "check: " in out and "Lane finished" in out, out[-1500:])
    put(work, "refinement/test-lane-plan.md", "# Test lane plan\n\nPriority: high\nFeature: none\n\nPlan it.\n")
    run(root, "tracking.py", "move", "test-lane-plan.md", "planning", "--as", "testqp/01.opus.test-lane-plan.md", "--approved", TODAY)
    done = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(scripts / "overnight/queue.ps1"), "-Lane", "testqp",
                           "-GoalDir", str(work / "planning/testqp"), "-RunDir", str(root / "rundir"), "-ClaudeExe", sys.executable,
                           "-ClaudePrefix", str(root / "fake_claude.py").replace("\\", "/")], capture_output=True, text=True, timeout=300)
    out = done.stdout + done.stderr
    check("a lane takes a planning item the way it takes a todo card", (work / "planning/testqp/ran/01.opus.test-lane-plan.md").is_file()
          and "planning/testqp/ran/01.opus.test-lane-plan.md" in (work / "todo.md").read_text(encoding="utf-8"), out[-1500:])


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--copy-of", type=Path)
    parser.add_argument("--viewer", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        temp = Path(temp).resolve()
        root = temp / "checkout"
        if args.copy_of:
            for name in ("work", "gamedesign"):
                shutil.copytree(args.copy_of / name, root / name)
            for path in args.copy_of.glob("*.md"):
                shutil.copy2(path, root)
            (root / "work/.take-notes.lock").unlink(missing_ok=True)  # the copy has no note taker
        else:
            old_files(root)
            (root / "work/queue").mkdir(exist_ok=True)
            check("the tool refuses files that were not converted", run(root, "tracking.py", "lists")[0] == 2)
            (root / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
            code, out = run(root, "tracking.py", "lists")[:2]
            check("the tool refuses a worktree", code == 2 and "not the main checkout" in out, out)
            (root / ".git").unlink()
        if "Written by scripts/tracking" not in (root / "work/todo.md").read_text(encoding="utf-8"):
            convert(root, temp, args.viewer)
        if not args.copy_of:
            work = root / "work"
            read = lambda rel: (work / rel).read_text(encoding="utf-8")
            check("conversion: todo line and stray card, old status notes dropped", "**high**, lane `shop`, approved 2026-01-02" in read("todo.md")
                  and "The owner's status note." not in read("todo.md") and (work / "queue/shop/unsorted/03.opus.stray.md").is_file(), read("todo.md"))
            check("conversion: backlog text and prose", "More shelves, many." in read("backlog.md") and "Prose kept (owner, 2026-01-01)." in read("backlog.md")
                  and "(on hold) Lamps." in read("backlog.md"), read("backlog.md"))
            check("conversion: a question gets its parts", "**Why I'm asking.** They open." in read("questions/20260101-doors.md")
                  and read("questions/20260101-doors.md").index("---") < read("questions/20260101-doors.md").index("**Why it matters.**"))
            check("conversion: archived concern closed, open one kept", (work / "oversights/done/20260101-gone.md").is_file() and "Till breaks" in read("suspectedoversights.md"))
            check("conversion: hand-kept Open work entries stay", "backlog/shelves.md, future-ideas.md" in read("features.md"))
            check("conversion: every feature gets its play-test lines", read("features.md").count(
                "- Checked: 2026-01-01\n- Test save: none\n- Playtested: not done\n- Feedback: not done\n") == 2, read("features.md"))
        git = checkout(root)
        flow(root, git)
        planning(root, git)
        merges(root, git)
        planted(root)
        together(root)
        if args.viewer:
            counts, problems = viewer(args.viewer, root)
            print(f"     viewer after: {counts}, {len(problems)} problems: " + "; ".join(f"{p['file']}: {p['text']}" for p in problems[:5]))
        if sys.platform == "win32":
            lane(root)
    print(f"\n{len(fails)} failed" if fails else "\nall passed")
    return bool(fails)


if __name__ == "__main__":
    sys.exit(main())
