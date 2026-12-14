"""The Haiku player's tool for one main quest dungeon (questbot 03). Wraps tools/qa/qa.py with the dungeon save.

  python tools/mainquest/play_dungeon.py <id> start     load the save (tools/mainquest/dungeon_saves.py made it), god mode,
                                                        autokill, Levitate ready; prints the goal and the quest state
  python tools/mainquest/play_dungeon.py <id> <qa command...>   any bot command, e.g. `quest`, `reach item`, `pos`
  python tools/mainquest/play_dungeon.py <id> check     is the goal met? (reads the quest and Daggerfall's log)
  python tools/mainquest/play_dungeon.py <id> end       check, write the run summary, end the session

Options before <id>: --slot N (session folder slot, so two players can run at once; default 1).
Files: <out>/saves/<id>.zds and .json, sessions in <out>/session<N>, results in <out>/results/<id>-*.txt.
Every acting command that worked is kept in results/<id>-commands.txt; when `end` finds the goal met, that becomes the
dungeon's replay, tools/mainquest/replays/<id>.txt (tools/mainquest/replay.py plays it back with no model).
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QA_PY = REPO / "tools" / "qa" / "qa.py"
OUT = Path(os.environ.get("DDQA_MQ_OUT", r"D:\dev\DoomDaggerfall-loop\review\questbot-mq"))


def env_for(slot):
    env = dict(os.environ)
    env.setdefault("DDQA_PLAY", r"D:\dev\DoomDaggerfall-loop\review\questbotb-session")
    env.setdefault("DDQA_BUILD", r"D:\dev\DoomDaggerfall-build\questbot\uzdoom\Release")
    env["DDQA_SESSION"] = str(OUT / ("session" if slot == "1" else f"session{slot}"))
    env.setdefault("DDQA_SECONDS", "2400")
    return env


def qa(env, words, t=900):
    p = subprocess.run([sys.executable, str(QA_PY), *words], env=env, capture_output=True, text=True, timeout=t)
    return p.stdout.strip()


def last_json(text):
    try:
        return json.loads(text.splitlines()[-1])
    except Exception:
        return {}


def check(meta, env, ask=None):
    """The goal, judged from Daggerfall's own state: a carried item, a quest foe's death, or tasks set since the load.
    ask(words) -> reply dict asks the bot in-process (replay.py); default: a qa.py process."""
    ask = ask or (lambda words: last_json(qa(env, words)))
    state = ask(["quest", meta["stage"]]).get("running") or []
    q = state[0] if state else {}
    kind, sym = meta["done"].split(":", 1)
    loaded = set()
    for s in meta.get("quest") or []:
        loaded |= set(s.get("tasks_set", []))
    new_tasks = sorted(set(q.get("tasks_set", [])) - loaded)
    df = Path(env["DDQA_SESSION"]) / "run" / "df.log"
    text = df.read_text(errors="replace") if df.exists() else ""
    if kind == "carry":
        met = any(i.split(" ")[0] == sym and i.endswith("(carried)") for i in q.get("items", []))
    elif kind == "kill":
        met = re.search(r"monsters: death .*quest foe " + re.escape(sym.strip("_")) + r"\b", text, re.I) is not None
    elif kind == "task":
        met = sym in q.get("tasks_set", [])
    else:  # click: the person's own task is set by Use on them; any new task is the evidence, judged by the reader.
        met = bool(new_tasks)
    return {"goal": meta["goal"], "met": met, "new_tasks": new_tasks, "quest_running": bool(state),
            "items": q.get("items"), "foes": q.get("foes")}


def main():
    args = sys.argv[1:]
    slot = "1"
    if args[:1] == ["--slot"]:
        slot, args = args[1], args[2:]
    if len(args) < 2:
        sys.exit(__doc__)
    ident, verb, rest = args[0], args[1], args[2:]
    meta = json.loads((OUT / "saves" / f"{ident}.json").read_text())
    env = env_for(slot)
    results = OUT / "results"
    results.mkdir(exist_ok=True)
    if verb == "start":
        session = Path(env["DDQA_SESSION"])
        if not (session / "uzdoom").exists():
            env["DDQA_DFU_BUILD"] = env.get("DDQA_DFU_BUILD", str(REPO / "daggerfall-unity-master" / "Builds" / "Windows64"))
            qa(env, ["assemble"], t=900)
        (results / f"{ident}-start.txt").write_text(time.strftime("%Y-%m-%d %H:%M:%S"))
        (results / f"{ident}-commands.txt").unlink(missing_ok=True)
        raw = qa(env, ["start", "--load", str(OUT / "saves" / f"{ident}.zds"), "--levitate", "--seconds", env["DDQA_SECONDS"]], t=240)
        out = last_json(raw)
        if not out.get("ok"):
            print(json.dumps({"ok": False, "start": out or raw[-1500:]}))
            return
        for _ in range(6):  # Boxes left open in the save.
            w = last_json(qa(env, ["window"]))
            if w.get("window") in (None, "none"):
                break
            c = [str(x) for x in w.get("choices", [])]
            qa(env, ["choose", "close"] if "close" in c else ["choose", "1"] if c else ["press", "enter"])
        qa(env, ["god", "on"])
        qa(env, ["autokill", "on"])
        print(json.dumps({"ok": True, "dungeon": meta["dungeon"], "goal": meta["goal"], "pos": out.get("pos"),
                          "quest": last_json(qa(env, ["quest", meta["stage"]])).get("running")}))
    elif verb == "check":
        print(json.dumps(check(meta, env)))
    elif verb == "end":
        c = check(meta, env)
        summary = qa(env, ["summary"], t=120)
        started = (results / f"{ident}-start.txt").read_text() if (results / f"{ident}-start.txt").exists() else "?"
        (results / f"{ident}-result.txt").write_text(f"started {started}, ended {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                                                     f"{json.dumps(c)}\n\n{summary}\n")
        qa(env, ["quit"], t=60)
        if c["met"]:
            save_replay(ident, meta, results, started)
        print(json.dumps(c))
    else:
        out = qa(env, [verb, *rest])
        record(results / f"{ident}-commands.txt", verb, rest, out)
        print(out)


READS = {"pos", "actors", "window", "quest", "quests", "journal", "inventory", "stats", "targets", "errors", "events",
         "summary", "exits", "guns", "damage", "doors", "wait"}


def record(path, verb, rest, out):
    """The acting commands, for tools/mainquest/replay.py: an actor ref (new every run) becomes kind@x,y,z."""
    if verb in READS or last_json(out).get("ok") is False:
        return  # A read or a failed command changed nothing.
    words = [verb, *rest]
    if verb == "reach" and rest:
        t = last_json(out).get("target") or {}
        if t.get("kind") and "x" in t:
            words[1] = f"{t['kind']}@{t['x']},{t['y']},{t['z']}"
    with open(path, "a") as f:
        f.write(" ".join(words) + "\n")


def save_replay(ident, meta, results, started):
    """A finished dungeon's commands become its replay (tools/mainquest/replays), with the player's time."""
    log = results / f"{ident}-commands.txt"
    if not log.exists():
        return
    took = "?"
    try:
        took = int(time.time() - time.mktime(time.strptime(started, "%Y-%m-%d %H:%M:%S")))
    except ValueError:
        pass
    head = (f"# {ident} {meta['dungeon']}: {meta['goal']}\n# player: {took} s (recorded {time.strftime('%Y-%m-%d')})\n"
            "# Recorded from the player's commands by play_dungeon.py; reads left out. kind@x,y,z is the nearest actor of\n"
            "# that kind to the spot.\n")
    (REPO / "tools" / "mainquest" / "replays" / f"{ident}.txt").write_text(head + log.read_text())


if __name__ == "__main__":
    main()
