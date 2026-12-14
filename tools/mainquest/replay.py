"""Replays the main quest dungeons a Haiku player finished: no model, unseen, as fast as it goes (weekly test).

  python tools/mainquest/replay.py                every dungeon in tools/mainquest/replays/; prints which passed and where
                                                  each failed one stopped
  python tools/mainquest/replay.py mq05 mq10      only these
  Options: --scale N   Doom's game speed (i_timescale; 1 is real time; default 4)
           --slot N    session folder slot (default 2; tools/mainquest/play_dungeon.py's slots)
           --break ID  also replay ID from a copy of its save whose goal step is broken on purpose (the quest's
                       "clicked npc" trigger moved to another person): that replay must fail.

Each replay loads the dungeon's save (tools/mainquest/dungeon_saves.py), sets god mode and autokill as the player's run
did, runs the recorded commands in this process (no qa.py start-up per command), and checks the goal (the quest step
or the item, from Daggerfall's own state) after every step, so it stops as soon as the goal is met. It compares what
happened, not timing. A replay file is one bot command per line; play_dungeon.py writes one when a player finishes.
Report: <out>/replay/report.txt and report.json.
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import play_dungeon as pd  # noqa: E402

REPLAYS = HERE / "replays"
WINDOW_VERBS = ("press", "choose", "type")  # Steps that answer a Daggerfall window.


def steps_of(path):
    return [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]


def haiku_seconds(path):
    m = re.search(r"^# player[^:]*: (\d+) s", path.read_text(), re.M)
    return int(m.group(1)) if m else None


def broken_save(meta, out):
    """A copy of the save with the goal's quest step broken: the "clicked npc <goal person>" trigger now waits for
    another person of the quest, so talking to the goal person sets nothing."""
    kind, sym = meta["done"].split(":", 1)
    if kind != "click":
        sys.exit(f"--break works on a talk-to goal (click:...); {meta['id']} is {meta['done']}")
    src = pd.OUT / "saves" / f"{meta['id']}.zds"
    dst = out / f"{meta['id']}-broken.zds"
    with zipfile.ZipFile(src) as z:
        text = z.read("doomerfall/daggerfall/QuestData.txt").decode("utf-8")
        others = [p.split(" ")[0] for p in meta["quest"][0]["people"] if p.split(" ")[0] != sym]
        at = text.index(f'"debugSource": "clicked npc {sym}"')
        end = text.index('"$type"', at)
        other = others[0]
        block = text[at:end].replace(f'"original": "{sym}"', f'"original": "{other}"').replace(
            f'"name": "{sym.strip("_")}"', f'"name": "{other.strip("_")}"')
        text = text[:at] + block + text[end:]
        with zipfile.ZipFile(dst, "w") as w:
            for i in z.infolist():
                data = text.encode("utf-8") if i.filename.endswith("QuestData.txt") else z.read(i.filename)
                w.writestr(i, data, compress_type=i.compress_type)
    return dst, f"clicked npc {sym} -> {other}"


class Bot:
    """qa.py's commands in this process: the session's paths are read once, when qa is imported."""

    def __init__(self, env):
        os.environ.update(env)
        sys.path.insert(0, str(pd.QA_PY.parent))
        import qa
        self.qa = qa

    def run(self, words, tries=0):
        buf = io.StringIO()
        argv = sys.argv
        sys.argv = ["qa.py", *words]
        try:
            with contextlib.redirect_stdout(buf):
                self.qa.main()
        finally:
            sys.argv = argv
        reply = pd.last_json(buf.getvalue())
        if words[0] == "reach" and str(reply.get("error", "")).startswith("nothing called") and tries < 20:
            time.sleep(0.5)  # Daggerfall's loot piles and people appear a moment after the load.
            return self.run(words, tries + 1)
        if words[0] == "face" and reply.get("job"):  # face turns over several tics: let it finish before the next step.
            self.qa.await_line(lambda o: o.get("id") == reply["job"] and o.get("done"), 4)
        return reply


def close_boxes(bot):
    """Closes Daggerfall message boxes (a talk, a notice) as a player would; other windows are the recording's to
    handle (mq10 presses escape on a loot window). Returns how many were closed."""
    n = 0
    for _ in range(6):
        w = bot.run(["window"])
        if w.get("window") != "DaggerfallMessageBox":
            break
        c = [str(x) for x in w.get("choices", [])]
        bot.run(["choose", "close"] if "close" in c else ["choose", "1"] if c else ["press", "enter"])
        n += 1
    return n


def start(env, save, scale):
    """Load the save as play_dungeon.py start does (boxes closed, god, autokill), then set Doom's speed."""
    out = pd.last_json(pd.qa(env, ["start", "--load", str(save), "--levitate", "--seconds", env["DDQA_SECONDS"]], t=240))
    if not out.get("ok"):
        return out
    for _ in range(6):
        w = pd.last_json(pd.qa(env, ["window"]))
        if w.get("window") in (None, "none"):
            break
        c = [str(x) for x in w.get("choices", [])]
        pd.qa(env, ["choose", "close"] if "close" in c else ["choose", "1"] if c else ["press", "enter"])
    pd.qa(env, ["god", "on"])
    pd.qa(env, ["autokill", "on"])
    if scale != 1:
        pd.qa(env, ["con", "i_timescale", str(scale)])
    return out


def replay(ident, env, scale, bot_box, save=None):
    meta = json.loads((pd.OUT / "saves" / f"{ident}.json").read_text())
    meta["id"] = ident
    steps = steps_of(REPLAYS / f"{ident}.txt")
    t0 = time.time()
    res = {"id": ident, "dungeon": meta["dungeon"], "goal": meta["goal"], "steps": len(steps), "scale": scale,
           "haiku_seconds": haiku_seconds(REPLAYS / f"{ident}.txt"), "save": str(save or pd.OUT / "saves" / f"{ident}.zds")}
    started = start(env, save or pd.OUT / "saves" / f"{ident}.zds", scale)
    res["load_seconds"] = round(time.time() - t0, 1)
    if not started.get("ok"):
        res.update(passed=False, stopped="start: the save did not load", detail=started)
    else:
        if bot_box[0] is None:
            bot_box[0] = Bot(env)
        bot = bot_box[0]
        ask = lambda words: bot.run(words)  # noqa: E731
        res.update(passed=False, stopped=None, step_seconds=[])
        for n, line in enumerate(steps, 1):
            ts = time.time()
            window = bot.run(["window"]).get("window")
            if line.split()[0] in WINDOW_VERBS:
                if window in (None, "none"):  # The window the player answered did not open this time: nothing to answer.
                    res["step_seconds"] += [round(time.time() - ts, 1), 0]
                    continue
            elif window not in (None, "none"):
                # The player was at the game when they gave this step. A window this run opened and theirs did not (a
                # pile's loot window: the replay faces piles more exactly) holds Doom paused: close it first.
                close_boxes(bot)
                if bot.run(["window"]).get("window") not in (None, "none"):
                    bot.run(["press", "escape"])
            reply = bot.run(line.split())
            res["step_seconds"].append(round(time.time() - ts, 1))
            if reply.get("ok") is False:
                res.update(stopped=f"step {n} `{line}` failed", detail=reply)
                break
            ts = time.time()
            c = pd.check(meta, env, ask)
            if not c["met"] and close_boxes(bot):  # A talk box holds Doom paused; the step may land as it closes.
                c = pd.check(meta, env, ask)
            res["step_seconds"].append(round(time.time() - ts, 1))  # (step, check) pairs
            if c["met"]:
                res.update(passed=True, stopped=f"goal met at step {n} of {len(steps)}", check=c)
                break
        else:
            c = pd.check(meta, env, ask)
            res.update(stopped=f"all {len(steps)} steps ran; goal not met", check=c)
        res["play_seconds"] = round(time.time() - t0 - res["load_seconds"], 1)
        res["errors"] = bot.run(["errors"]).get("errors")
    pd.qa(env, ["quit"], t=60)
    res["seconds"] = round(time.time() - t0, 1)
    return res


def main():
    args = sys.argv[1:]
    scale, slot, broken = 4.0, "2", []
    for flag in ("--scale", "--slot", "--break"):
        while flag in args:
            i = args.index(flag)
            val = args[i + 1]
            del args[i:i + 2]
            if flag == "--scale":
                scale = float(val)
            elif flag == "--slot":
                slot = val
            else:
                broken.append(val)
    scale = int(scale) if scale == int(scale) else scale
    ids = args or sorted(p.stem for p in REPLAYS.glob("*.txt"))
    env = pd.env_for(slot)
    env["DDQA_SECONDS"] = "600"
    session = Path(env["DDQA_SESSION"])
    if not (session / "uzdoom").exists():
        env["DDQA_DFU_BUILD"] = env.get("DDQA_DFU_BUILD", str(pd.REPO / "daggerfall-unity-master" / "Builds" / "Windows64"))
        pd.qa(env, ["assemble"], t=900)
    for name in ("uzdoom.exe", "uzdoom.pk3"):  # The session's engine must be the build's (an old one cannot see loot piles).
        src, dst = Path(env["DDQA_BUILD"]) / name, session / "uzdoom" / name
        if src.exists() and (not dst.exists() or src.stat().st_mtime != dst.stat().st_mtime):
            shutil.copy2(src, dst)
    out = pd.OUT / "replay"
    out.mkdir(parents=True, exist_ok=True)
    bot_box = [None]
    results = []
    for ident in ids:
        r = replay(ident, env, scale, bot_box)
        results.append(r)
        print(json.dumps({k: r[k] for k in ("id", "passed", "stopped", "seconds", "haiku_seconds")}), flush=True)
    for ident in broken:
        meta = json.loads((pd.OUT / "saves" / f"{ident}.json").read_text())
        meta["id"] = ident
        save, what = broken_save(meta, out)
        r = replay(ident, env, scale, bot_box, save)
        r.update(id=f"{ident} (broken on purpose: {what})", expect="fail")
        results.append(r)
        print(json.dumps({k: r[k] for k in ("id", "passed", "stopped", "seconds")}), flush=True)
    lines = [f"Main quest replay, {time.strftime('%Y-%m-%d %H:%M')}, Doom speed x{scale}"]
    for r in results:
        verdict = ("FAILED as it should" if not r["passed"] else "PASSED (should have failed)") if r.get("expect") == "fail" \
            else ("passed" if r["passed"] else "FAILED")
        lines.append(f"{r['id']} {r['dungeon']}: {verdict}; {r['stopped']}; {r['seconds']} s "
                     f"(load {r.get('load_seconds')} s, play {r.get('play_seconds')} s; Haiku {r.get('haiku_seconds')} s)")
    (out / "report.txt").write_text("\n".join(lines) + "\n")
    (out / "report.json").write_text(json.dumps(results, indent=1))
    print("\n".join(lines))
    bad = [r for r in results if r["passed"] == (r.get("expect") == "fail")]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
