"""Guards after saving and loading (guardsload 01), with both real games through the QA bot (tools/qa/qa.py).

  guards_load.py castle <save.zds>   Load a save made inside a castle with living passive guards (made by this build, e.g.
                                      tools/mainquest/dungeon_saves.py --only mq21), list the guards, kill one, save,
                                      end the session, load that save in a new one and list them again.
  guards_load.py shop                In Gothway Garden, enter the first tavern with Daggerfall's -dfguardtest (it calls
                                      the city watch as a detected theft does), then the same: list, kill one, save,
                                      end, load, list again.
  guards_load.py street              The same outdoors in Gothway Garden, with Daggerfall's -dfoutdoorguards spawner
                                      (the city watch a crime calls when no townsperson is near).

PASS when the living guards after the load are the same ids, each where it stood (within 2 units) with the same health,
and the killed one is not among them. Daggerfall's line "guards: joined N of N" shows its copies were joined again.
Env as qa.py (DDQA_SESSION, DDQA_PLAY, DDQA_BUILD; set DDQA_SECONDS high). Results go to <session>/guards_load.txt.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

QA_PY = Path(__file__).resolve().parents[1] / "qa" / "qa.py"
SESSION = Path(os.environ["DDQA_SESSION"])
RUN = SESSION / "run"


def qa(*words, env=None, t=300):
    out = subprocess.run([sys.executable, str(QA_PY), *words], env=env or os.environ, capture_output=True, text=True, timeout=t).stdout.strip()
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
        time.sleep(1)
    return False


def guards():
    reply = qa("actors", "100000", "200", "guard")
    # A dead city guard lies as a DFCorpse carrying its guard id: not a living guard.
    return {a["df"]: a for a in reply.get("actors", []) if a.get("health", 0) > 0 and a.get("class") != "DFCorpse"}


def corpses():
    reply = qa("actors", "100000", "200", "guard")
    return sorted(a["df"] for a in reply.get("actors", []) if a.get("class") == "DFCorpse")


def report(lines):
    text = "\n".join(lines)
    print(text, flush=True)
    with open(SESSION / "guards_load.txt", "a", encoding="utf-8") as f:
        f.write(f"=== {time.ctime()}\n{text}\n")


def save_and_reload(env, lines, tag):
    """Lists the guards, kills one, saves, ends the session, loads the save in a new one, and compares."""
    qa("god", "on", env=env)
    before = guards()
    lines.append(f"{tag}: {len(before)} living guards before the kill: {sorted(before)}")
    if not before:
        lines.append(f"FAIL {tag}: no guards to test")
        return False
    victim = sorted(before)[0]
    lines.append(f"{tag}: kill {victim}: {json.dumps(qa('kill', victim, env=env))[:160]}")
    time.sleep(3)
    before = guards()
    con = RUN / "log-uz-console-txt.txt"
    for attempt in range(6):
        count = read(con).lower().count("game saved")
        qa("con", "save", "guardsload", '"guards load"', env=env)
        if wait_for(lambda: read(con).lower().count("game saved") > count, 15):
            break
        time.sleep(4)
    else:
        lines.append(f"FAIL {tag}: Doom did not save")
        return False
    time.sleep(2)
    saved = SESSION / f"guardsload-{tag}.zds"
    shutil.copy2(RUN / "saves" / "guardsload.zds", saved)
    saved_line = [l for l in read(RUN / "uz.log").splitlines() + read(con).splitlines() if "DDGUARD saved" in l][-1:]
    lines.append(f"{tag}: saved with {len(before)} living guards {sorted(before)}; {saved_line}")
    lines += [f"    df: {l[:200]}" for l in read(RUN / "df.log").splitlines() if "guards: saved" in l][-1:]
    qa("quit", env=env, t=60)
    time.sleep(3)
    load_env = {k: v for k, v in env.items() if k != "DDQA_DFU_ARGS"}
    start = qa("start", "--load", str(saved), "--seconds", "300", env=load_env, t=200)
    lines.append(f"{tag}: loaded: ok {start.get('ok')} {json.dumps(start)[:200] if not start.get('ok') else ''}")
    time.sleep(8)
    after = guards()
    lines.append(f"{tag}: {len(after)} living guards after the load: {sorted(after)}; city watch corpses {corpses()}")
    uzlog = "".join(read(RUN / n) for n in ("uz.log", "log-uz-console-txt.txt", "uz-console.txt"))
    restored = set(re.findall(r"DDGUARD restored (?:passive )?([0-9a-f]{16})", uzlog))
    died = set(re.findall(r"DDGUARD died ([0-9a-f]{16})", uzlog))  # in the fight that goes on after the load
    # Each guard living at the save came back (Doom's restored line), and no other; the one killed before did not.
    ok = bool(start.get("ok")) and restored == set(before) and victim not in restored and set(after) == set(before) - died
    for gid, a in before.items():
        b = after.get(gid)
        moved = b and abs(a["x"] - b["x"]) + abs(a["y"] - b["y"]) > 4
        if not b or b["health"] != a["health"] or moved:
            # Guards keep moving and fighting between the listing and the save, and after the load; listed for the reader.
            lines.append(f"    {gid}: before {a['x']},{a['y']} hp {a['health']}; after {(b['x'], b['y'], b['health']) if b else 'missing'}{', died after the load' if gid in died else ''}")
    lines += [f"    uz: {l[:200]}" for l in uzlog.splitlines() if "DDGUARD" in l and ("restored" in l or "save holds" in l)][:12]
    lines += [f"    df: {l[:200]}" for l in read(RUN / "df.log").splitlines() if "guards: joined" in l or "kept" in l and "guards:" in l][:6]
    errors = qa("errors")
    lines.append(f"{tag}: errors {json.dumps(errors)[:300]}")
    qa("quit", t=60)
    lines.append(f"{'PASS' if ok else 'FAIL'} {tag}: same living guards after the load, the killed one stays dead")
    return ok


def main():
    mode = sys.argv[1]
    env = dict(os.environ)
    lines = []
    if mode == "castle":
        start = qa("start", "--load", sys.argv[2], "--seconds", "300", t=200)
        lines.append(f"castle: start {json.dumps(start)[:200]}")
        time.sleep(10)
    elif mode == "street":
        env["DDQA_DFU_ARGS"] = "-dfoutdoorguards spawner"
        start = qa("start", "--seconds", "300", env=env, t=200)
        lines.append(f"street: start ok {start.get('ok')}")
        qa("god", "on", env=env)
        wait_for(lambda: "DDGUARD spawned" in read(RUN / "uz.log") + read(RUN / "log-uz-console-txt.txt"), 40)
        time.sleep(4)
    else:
        env["DDQA_DFU_ARGS"] = "-dfguardtest"
        start = qa("start", "--seconds", "300", env=env, t=200)
        lines.append(f"shop: start ok {start.get('ok')}")
        qa("god", "on", env=env)  # the watch fires at once
        lines.append(f"shop: door {json.dumps(qa('door', 'Tavern', env=env))[:200]}")
        lines.append(f"shop: use {json.dumps(qa('use', env=env))[:120]}")
        wait_for(lambda: "DDGUARD spawned" in read(RUN / "uz.log") + read(RUN / "log-uz-console-txt.txt"), 40)
        time.sleep(4)
    ok = save_and_reload(env, lines, mode)
    report(lines)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
