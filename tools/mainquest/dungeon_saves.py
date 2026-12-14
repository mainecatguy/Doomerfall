"""Main quest dungeon saves for the Haiku player (questbot 03): one Doomerfall save at the start of each main quest
dungeon, with that stage's quest running and a very powerful character (every attribute and skill 100, 50 lockpicks,
100,000 gold: the QA bot's `power`).

  python tools/mainquest/dungeon_saves.py                 make every save again (about 2 minutes each, minimized)
  python tools/mainquest/dungeon_saves.py --only mq15 mq21 make only these
  python tools/mainquest/dungeon_saves.py --list          print the dungeons and their goals
  python tools/mainquest/dungeon_saves.py --assemble      (re)build the session folder first (after a game build)

Each save is made in a paired QA session (tools/qa/qa.py) started with Daggerfall's test flags
`-dfmainquesttest STAGE -dfmainquestenter -dfmainquestkeep -dfmainquestset STAGE:TASKS`: the stage starts, the listed
tasks are set (the offer's yes), the player is moved into the stage's dungeon, and the stage is left running. The bot
closes the stage's message boxes, sends `power`, and Doom's console `save` writes the bundle (both halves, today's
format). Saves land in <out>/saves/<id>.zds with <out>/saves/<id>.json (stage, dungeon, goal, foe ids) beside them, and
<out>/saves/report.txt lists every result. A failed dungeon does not stop the others.

Environment (defaults in brackets): DDQA_PLAY [review/questbotb-session, the joined quest bot build; any scripts/play/install.py folder works], DDQA_BUILD [DoomDaggerfall-build/questbot UZDoom Release, built from this checkout],
DDQA_DFU_BUILD [this checkout's daggerfall-unity-master/Builds/Windows64], output --out [review/questbot-mq].
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QA_PY = REPO / "tools" / "qa" / "qa.py"
LOOP = Path(r"D:\dev\DoomDaggerfall-loop")

# id, stage, tasks set before the move (the offer's yes and what places the dungeon's target), dungeon, goal for the
# player, and how the run is judged done: "carry:<item symbol>", "kill:<foe symbol>", "click:<person symbol>",
# "task:<task symbol>" (read with the bot's `quest` command).
DUNGEONS = [
    ("mq01", "S0000001", "yes", "Fortress of Fhojum", "Find and pick up Prince Lhotun's death certificate.", "carry:deathCertificate"),
    ("mq03", "S0000003", "yes", "Shedungent", "Find and pick up the horn.", "carry:horn"),
    ("mq04", "S0000004", "yes+_S.02_", "Scourg Barrow", "Carrying letter44, find the necromancer (_necs_) and use (talk to) them.", "task:_S.04_"),
    ("mq05", "S0000005", "yes", "Shedungent", "Find Nulfaga and use (talk to) her.", "click:_nulfaga_"),
    ("mq07", "S0000007", "yes", "Tristore Laboratory", "Find and pick up the quest item placed in the laboratory.", "carry:_I.01_"),
    ("mq08", "S0000008", "", "Shedungent", "Find Nulfaga and use (talk to) her.", "click:_nulfaga_"),
    ("mq10", "S0000010", "yes", "Castle Llugwych", "Find and pick up the reward item.", "carry:_reward_"),
    ("mq11", "S0000011", "yes", "Orsinium", "Find and pick up Chapter 6 of Barenziah's book.", "carry:Chapter6"),
    ("mq13", "S0000013", "yes", "Castle Necromoghan", "Find and pick up Mynisera's letters (the treasure).", "carry:_treasure_"),
    ("mq15", "S0000015", "", "Woodborne Hall", "Kill Woodborne, then find and pick up his diary.", "kill:Woodborne"),
    ("mq16", "S0000016", "", "Mantellan Crux", "Reach the end of Mantellan Crux (the stage's _S.01_, set by the dungeon's own trigger).", "task:_S.01_"),
    ("mq17", "S0000017", "yes", "Castle Wayrest", "Find and pick up the painting.", "carry:_item_"),
    ("mq18", "S0000018", "", "random dungeon (_crypt_)", "Find and kill the mummy.", "kill:_mummy_"),
    ("mq20", "S0000020", "yes+_S.00_", "Orsinium", "Find and pick up the Emperor's letter.", "carry:EmperorsLetter"),
    ("mq21", "S0000021", "yes", "Castle Sentinel", "Kill the lich.", "kill:_lich_"),
    ("mq500", "S0000500", "", "Castle Sentinel", "Find the traitor (_traitor_) and use (talk to) them.", "click:_traitor_"),
    ("mq501", "S0000501", "_S.00_+_S.05_", "Castle Wayrest", "Find and kill the traitor Lord K'avar (_mtraitor_).", "kill:_mtraitor_"),
    ("mq502", "S0000502", "", "Direnni Tower", "Find the rebel (_rebel_) and use (talk to) them.", "click:_rebel_"),
    ("mq503", "S0000503", "", "random dungeon (_itemdung_ or _keydung_)", "Find and kill the guardian, or find and pick up the key.", "kill:_guardian_"),
]


def qa(env, *words, t=300):
    out = subprocess.run([sys.executable, str(QA_PY), *words], env=env, capture_output=True, text=True, timeout=t).stdout.strip()
    try:
        return json.loads(out.splitlines()[-1])
    except Exception:
        return {"raw": out[-400:]}


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def wait_for(test, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(2)
    return False


def close_windows(env):
    for _ in range(10):  # The stage's message boxes, closed as a player would.
        w = qa(env, "window")
        if w.get("window") in (None, "none"):
            return
        c = [str(x) for x in w.get("choices", [])]
        qa(env, *(["choose", "close"] if "close" in c else ["choose", "1"] if c else ["press", "enter"]))
        time.sleep(1)


def make(d, env, session, saves):
    ident, stage, tasks, dungeon, goal, done = d
    run = session / "run"
    env = dict(env, DDQA_DFU_ARGS=f"-dfmainquesttest {stage} -dfmainquestenter -dfmainquestkeep" + (f" -dfmainquestset {stage}:{tasks}" if tasks else ""))
    t0 = time.time()
    lines = []
    start = qa(env, "start", "--seconds", "900", t=180)
    if not start.get("ok"):
        return False, [f"start failed: {json.dumps(start)[:300]}"]
    qa(env, "god", "on")  # The stage's foes come at once; a level 1 character dies within seconds (manager, 2026-12-14).
    df = run / "df.log"
    if not wait_for(lambda: re.search(stage + r" (kept running|enter skipped|START FAIL)", read(df)), 300):
        return False, ["the stage never reported kept running in 300 s"]
    text = read(df)
    kept = re.search(stage + r" kept running in (.*)", text)
    if not kept:
        return False, [l for l in text.splitlines() if stage in l and ("FAIL" in l or "skipped" in l)][:3]
    lines.append(f"kept running in {kept.group(1).strip()}")
    close_windows(env)
    power = qa(env, "power")
    lines.append(f"power: level {power.get('level')}, hp {power.get('hp')}/{power.get('max_hp')}, lockpicks {power.get('lockpicks')}, gold {power.get('gold')}")
    state = qa(env, "quest", stage)
    pos = qa(env, "pos")
    con = run / "log-uz-console-txt.txt"  # Doom's +logfile, as the launcher names it
    for attempt in range(6):  # "Cannot save right now. Daggerfall is not ready": a box or the stage still busy.
        before = read(con).lower().count("game saved")
        qa(env, "con", "save", ident, f'"MQ {ident} {dungeon}"')
        if wait_for(lambda: read(con).lower().count("game saved") > before, 15):
            break
        close_windows(env)
        time.sleep(5)
    else:
        return False, lines + ["Doom did not save in 6 tries (" + " | ".join(l for l in read(con).splitlines() if "save" in l.lower() and "bridge] save" not in l)[-300:] + ")"]
    time.sleep(2)
    bundle = run / "saves" / f"{ident}.zds"
    shutil.copy2(bundle, saves / bundle.name)
    meta = {"id": ident, "stage": stage, "tasks": tasks, "dungeon": dungeon, "place": kept.group(1).strip(), "goal": goal, "done": done,
            "map": pos.get("map"), "start": [pos.get("x"), pos.get("y"), pos.get("z")], "quest": state.get("running"),
            "made": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0)}
    (saves / f"{ident}.json").write_text(json.dumps(meta, indent=1))
    lines.append(f"saved {bundle.name} ({bundle.stat().st_size // 1024} KB) on {pos.get('map')} at {meta['start']}, {meta['seconds']} s")
    return True, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--out", type=Path, default=LOOP / "review" / "questbot-mq")
    a = ap.parse_args()
    todo = [d for d in DUNGEONS if not a.only or d[0] in a.only]
    if a.list:
        for d in todo:
            print(f"{d[0]:6} {d[1]} {d[3]}: {d[4]} (done: {d[5]})")
        return
    session, saves = a.out / "session", a.out / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.setdefault("DDQA_PLAY", str(LOOP / "review" / "questbotb-session"))
    env.setdefault("DDQA_BUILD", r"D:\dev\DoomDaggerfall-build\questbot\uzdoom\Release")
    env.setdefault("DDQA_DFU_BUILD", str(REPO / "daggerfall-unity-master" / "Builds" / "Windows64"))
    env["DDQA_SESSION"] = str(session)
    env.setdefault("DDQA_SECONDS", "900")
    if a.assemble or not (session / "uzdoom").exists():
        print(qa(env, "assemble", t=600))
    report = []
    for d in todo:
        try:
            ok, lines = make(d, env, session, saves)
        except Exception as e:  # One dungeon never stops the others.
            ok, lines = False, [f"{type(e).__name__}: {e}"]
        qa(env, "quit", t=60)
        row = f"{d[0]} {d[1]} {d[3]}: {'OK' if ok else 'FAILED'}; " + "; ".join(lines)
        print(row, flush=True)
        report.append(row)
        time.sleep(3)
    (saves / "report.txt").write_text("\n".join(report) + "\n")
    sys.exit(0 if all(" OK;" in r for r in report) else 1)


if __name__ == "__main__":
    main()
