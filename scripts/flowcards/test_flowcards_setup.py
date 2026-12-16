#!/usr/bin/env python3
"""End-to-end test of Doomerfall's FlowCards setup, on a copy of this checkout's work/ in a temporary folder.

Starts FlowCards' own server on the copy, lists the board, and sends real cards to every state through its HTTP API
(so through move_card.py and tracking.py). After each send it checks the card is listed in that state at the path
FlowCards got back, and that `tracking.py check` reports no problem that was not there before. Also checks undo and a
refused move. Nothing in this checkout changes.

  python scripts/flowcards/test_flowcards_setup.py [--flowcards <FlowCards folder>] [--keep]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"\n     {detail}"), flush=True)
    if not ok:
        FAILS.append(name)


def make_copy(temp):
    """A main-checkout-like copy: work/, the scripts, the config, root files; other folders are junctions (for links)."""
    root = temp / "project"
    shutil.copytree(REPO / "work", root / "work", ignore=shutil.ignore_patterns(".tracking.lock", "*.tmp"))
    for sub in ("tracking", "flowcards"):
        shutil.copytree(REPO / "scripts" / sub, root / "scripts" / sub, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(REPO / ".flowcards", root / ".flowcards", ignore=lambda d, names: [n for n in names if n != "config.json"])
    for path in REPO.iterdir():
        target = root / path.name
        if path.is_file() and path.name != ".git":
            shutil.copy2(path, target)
        elif path.is_dir() and not target.exists() and path.name != ".git" and os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(target), str(path)], capture_output=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)  # tracking.py runs only where .git is a folder
    return root


def problems(root):
    done = subprocess.run([sys.executable, str(root / "scripts/tracking/tracking.py"), "check"], cwd=root,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = done.stdout.splitlines()
    return {line for line in lines if line.startswith("`")}, done.stdout[-400:] + done.stderr


class Board:
    def __init__(self, flowcards, root):
        sys.path.insert(0, str(flowcards))
        import flowcards as fc
        self.store = fc.Store(str(root), fc.load_config(str(root), None))
        self.server = fc.make_server(self.store, 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def call(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.url + path, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            return json.loads(e.read())

    def states(self):
        """{state: {card id: path}}"""
        return {s["name"]: {c["id"]: c["path"] for c in s["cards"]} for s in self.call("/api/board")["states"]}

    def id_of(self, path):
        return next(cid for cards in self.states().values() for cid, p in cards.items() if p == path)

    def send(self, cid, to):
        result = self.call("/api/send", {"ids": [cid], "to": to})
        return result, result.get("results", [{}])[0]


def header(root, rel):
    text = (root / rel).read_text(encoding="utf-8")
    return dict(re.findall(r"(?m)^(Approved|Closed|Sent back): (.*)$", text))


def held_up(root):
    """File names that an open question's Holds up line names."""
    lines = [m for q in (root / "work/questions").glob("*.md")
             for m in re.findall(r"(?m)^Holds up: (.*)$", q.read_text(encoding="utf-8"))]
    return {Path(ref.strip().strip("`")).name for line in lines for ref in line.split(",")}


def pick(board, root, state, baseline, test, waiting=False):
    """A card in the state with no problems of its own; held up by a question only if `waiting`."""
    names = held_up(root)
    for cid, path in board.states()[state].items():
        if not any(f"`{path.removeprefix('work/')}`" in p for p in baseline) and (Path(path).name in names) == waiting \
                and test((root / path).read_text(encoding="utf-8")):
            return cid, path
    return None, None


def linked_backlog_card(root, board, baseline):
    """((card id, path), [card paths that link it as work/backlog/<name>.md]): the owner's move of 2026-12-15 if its
    card is still in backlog, otherwise the first backlog card an open backlog or refinement card links to."""
    backlog = board.states()["backlog"]
    others = [p for s in ("backlog", "refinement") for p in board.states()[s].values()
              if not any(f"`{p.removeprefix('work/')}`" in b for b in baseline)]
    texts = {p: (root / p).read_text(encoding="utf-8") for p in others}
    order = sorted(backlog.items(), key=lambda c: c[1] != "work/backlog/ammo-and-materials-mod.md")
    for cid, path in order:
        users = [p for p, t in texts.items() if p != path and f"`{path}`" in t]
        if users:
            return (cid, path), users
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flowcards", default=os.environ.get("FLOWCARDS") or next(
        (p for p in [r"D:\dev\FlowCards", r"D:\dev\DoomDaggerfall-loop\review\20261214-flowcards\FlowCards"]
         if Path(p, "flowcards.py").is_file()), ""))
    ap.add_argument("--keep", action="store_true", help="keep the temporary copy")
    ap.add_argument("--try", dest="try_it", action="store_true",
                    help="no test: open FlowCards in the browser on the copy, to try sends without moving real cards")
    args = ap.parse_args()
    temp = Path(tempfile.mkdtemp(prefix="flowcards-setup-"))
    try:
        root = make_copy(temp)
        if args.try_it:
            board = Board(Path(args.flowcards), root)
            print(f"FlowCards on a copy of the cards in {root}\nOpen {board.url}/\nPress Enter here to stop and delete the copy.")
            import webbrowser
            webbrowser.open(board.url + "/")
            input()
            board.server.shutdown()
            return 0
        baseline, raw = problems(root)
        print(f"baseline: {len(baseline)} problems in the copy")
        board = Board(Path(args.flowcards), root)
        states = board.states()
        check("FlowCards lists every state in the config",
              list(states) == ["backlog", "refinement", "planning", "todo", "least", "done", "rejected"], list(states))
        for name, cards in states.items():
            print(f"  {name}: {len(cards)} cards")
        check("backlog, refinement, todo and done have cards",
              all(states[n] for n in ("backlog", "refinement", "todo", "done")), {n: len(c) for n, c in states.items()})

        def after(name, cid, to, result):
            path = board.states()[to].get(cid)
            new = problems(root)[0] - baseline
            check(f"{name}: listed in {to}", result.get("ok") and path == result.get("path"), (result, path))
            check(f"{name}: tracking.py check has no new problems", not new, sorted(new)[:5])
            return path

        ready = lambda text: re.search(r"(?i)done when", text) and re.search(r"(?m)^Priority: (?!unknown)", text) \
            and re.search(r"(?m)^Feature: ", text) and "Feature: unknown" not in text
        named_lane = lambda path, text: re.search(r"(?im)(?:^|[.!]\s+)\W{0,2}lane\W{0,2}:", text) or \
            (re.match(r"([a-z0-9][\w-]*?)-\d\d-", Path(path).name) and
             (root / "work/queue" / re.match(r"([a-z0-9][\w-]*?)-\d\d-", Path(path).name).group(1)).is_dir())
        lanes = {p: named_lane(p, (root / p).read_text(encoding="utf-8")) for p in board.states()["refinement"].values()}
        cid, path = pick(board, root, "refinement", baseline, lambda text: ready(text) and not any(
            lanes[p] for p in lanes if (root / p).read_text(encoding="utf-8") == text))
        if cid:
            print(f"refinement card that names no lane: {path}")
            _, r = board.send(cid, "todo")
            check("a card that names no lane is refused, not given a made-up lane",
                  not r.get("ok") and "names no lane" in (r.get("error") or "")
                  and board.states()["refinement"].get(cid) == path
                  and not (root / "work/queue/unassigned").exists(), r)
        cid, path = pick(board, root, "refinement", baseline, lambda text: ready(text) and any(
            lanes[p] for p in lanes if (root / p).read_text(encoding="utf-8") == text)
            and re.search(r"(?i)\bmodel\W{0,4}:", text))
        check("found a refinement card ready for todo", cid, "none without problems")
        if cid:
            print(f"refinement card: {path}")
            result, r = board.send(cid, "todo")
            path = after("refinement -> todo", cid, "todo", r)
            check("todo name and approval", path and re.fullmatch(r"work/queue/[\w-]+/\d\d\.\w+\.[^/]+\.md", path)
                  and re.fullmatch(r"\d{4}-\d\d-\d\d", header(root, path).get("Approved", "")), path)
            undo = board.call("/api/undo", {"move_id": result["move_id"]})
            path = board.states()["refinement"].get(cid)
            check("undo puts it back in refinement", undo["results"][0]["ok"] and path, undo)
            check("undo: no new problems", not problems(root)[0] - baseline)
            for to in ("planning", "refinement", "backlog", "refinement", "todo", "refinement", "done", "rejected",
                       "refinement"):
                _, r = board.send(cid, to)
                path = after(f"-> {to}", cid, to, r)
            if path:
                check("reopened card has no Closed line", "Closed" not in header(root, path), header(root, path))
        cid, path = pick(board, root, "backlog", baseline, lambda text: True)
        if cid:
            print(f"backlog card: {path}")
            _, r = board.send(cid, "planning")
            # Refused by tracking.py (only refinement goes to planning), or first because the card names no lane
            check("backlog -> planning is refused with the reason, and no lane is made up",
                  not r.get("ok") and re.search(r"refinement|names no lane", r.get("error") or "")
                  and board.states()["backlog"].get(cid) == path and not (root / "work/planning/unassigned").exists(), r)
            for to in ("rejected", "backlog"):
                _, r = board.send(cid, to)
                after(f"backlog card -> {to}", cid, to, r)
        cid, path = pick(board, root, "backlog", baseline, lambda text: True)
        if cid:
            print(f"backlog card to Least Concern: {path}")
            listing = (root / "work/least-priority.md").read_text(encoding="utf-8")
            _, r = board.send(cid, "least")
            least = after("backlog card -> least", cid, "least", r)
            check("least: listed in least-priority.md", least and f"]({least[5:]})" in
                  (root / "work/least-priority.md").read_text(encoding="utf-8"), least)
            _, r = board.send(cid, "backlog")
            after("least card -> backlog", cid, "backlog", r)
            check("least: its line is gone again", (root / "work/least-priority.md").read_text(encoding="utf-8").strip()
                  == listing.strip())
        linked = linked_backlog_card(root, board, baseline)
        if linked:
            (cid, path), users = linked
            print(f"backlog card other cards link to, to Least Concern: {path} (linked from {', '.join(users)})")
            _, r = board.send(cid, "least")
            least = after("linked card -> least", cid, "least", r)
            check("linked card -> least: the linking cards now name its new place",
                  least and all(least in (root / u).read_text(encoding="utf-8") and path not in
                                (root / u).read_text(encoding="utf-8") for u in users), (least, users))
            _, r = board.send(cid, "backlog")
            after("linked least card -> backlog", cid, "backlog", r)
        else:
            check("found a backlog card that another open card links to", False, "none")
        old = next(iter(board.states()["least"].items()), None)
        if old:
            cid, path = old
            print(f"Least Concern card: {path}")
            _, r = board.send(cid, "refinement")
            if r.get("ok"):
                after("least card -> refinement", cid, "refinement", r)
                _, r = board.send(cid, "least")
                after("refinement card -> least", cid, "least", r)
            else:
                check("least -> refinement refused only with tracking.py's reason, and the card stays",
                      "tracking.py check" in (r.get("error") or "") and board.states()["least"].get(cid) == path, r)
        cid, path = pick(board, root, "refinement", baseline, lambda text: True, waiting=True)
        if cid:
            print(f"card a question holds up: {path}")
            _, r = board.send(cid, "rejected")
            check("rejecting a card an open question holds up is refused with the reason",
                  not r.get("ok") and "questions/" in (r.get("error") or "") and board.states()["refinement"].get(cid) == path, r)
        cid, path = pick(board, root, "todo", baseline, lambda text: True)
        if cid:
            print(f"todo card: {path}")
            for to in ("done", "todo"):
                _, r = board.send(cid, to)
                after(f"todo card -> {to}", cid, to, r)
        board.server.shutdown()
    finally:
        if args.keep:
            print(f"kept {temp}")
        else:
            remove_tree(temp)
    print(f"{len(FAILS)} failed" if FAILS else "all passed")
    return 1 if FAILS else 0


def remove_tree(temp):
    """Removes the copy without following junctions into the real checkout."""
    for dirpath, dirnames, filenames in os.walk(temp, topdown=True):
        for d in list(dirnames):
            full = os.path.join(dirpath, d)
            if os.path.islink(full) or (os.name == "nt" and is_junction(full)):
                os.rmdir(full)
                dirnames.remove(d)
    shutil.rmtree(temp, ignore_errors=True)


def is_junction(path):
    try:
        return bool(os.lstat(path).st_file_attributes & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT
    except (OSError, AttributeError):
        return False


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
