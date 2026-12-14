"""The questbot 01 check: drives a paired session only through qa.py commands and prints PASS/FAIL per step.

  python windows_check.py        (same DDQA_* environment as qa.py; DDQA_DFU_BUILD must name a Daggerfall build with
                                  DoomerfallQaTest.cs)

Steps: take the Fighters Guild quest in Gothway Garden (read the offer, answer yes, read the quest message, see it in
quests and the journal); use an item and drop one in the inventory; answer Daggerfall's riddle box wrong, then right;
fast travel to Daggerfall; then, in a second session, rest an hour in Privateer's Hold. Setup used: the door teleport,
teleports beside the guild's quest giver and to its exit door (interiors have no walk graph), the riddle box, and god
mode and kills of the monsters near the dungeon entrance before resting. Every command and reply stays in the
session's qa folder; each session's run summary lists its setup.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

QA = Path(__file__).resolve().parent / "qa.py"
QUEST_GIVER = ("56", "66", "nan", "0")  # Gothway Garden's GuildHall 26 (Fighters Guild): Bedore Kingfield, "Get Quest", at (96, 66)
results = []


def qa(*words, quiet=False):
    out = subprocess.run([sys.executable, str(QA), *words], capture_output=True, text=True).stdout.strip()
    try:
        got = json.loads(out.splitlines()[-1]) if out else {}
    except ValueError:
        got = {"raw": out}
    if not quiet:
        print(">", " ".join(words), "->", json.dumps(got)[:300], flush=True)
    return got


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (": " + detail if detail else ""), flush=True)
    return ok


def wait_window(match, seconds=10):
    end, w = time.time() + seconds, {}
    while time.time() < end:
        w = qa("window", quiet=True)
        if match(w):
            return w
        time.sleep(0.5)
    return w


def wait_map(prefix, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        p = qa("pos", quiet=True)
        if str(p.get("map", "")).upper().startswith(prefix):
            return p
        time.sleep(0.5)
    return None


def session(steps, *start):
    if not check("start " + " ".join(start), qa("start", *start).get("ok")):
        return
    try:
        steps()
    finally:
        qa("summary")
        check("no errors in Doom's logs", not qa("errors").get("errors"))
        qa("quit")


def main():
    session(run)
    session(rest, "--dungeon")
    print(f"{sum(results)}/{len(results)} passed")


def run():
    # 1. A quest from a person.
    qa("door", "GuildHall")
    qa("use")
    check("entered the guild hall", wait_map("DDS") is not None)
    qa("teleport", *QUEST_GIVER)
    qa("use")
    w = wait_window(lambda w: w.get("window") != "none")
    check("the quest giver's window", "Get Quest" in w.get("text", ""), w.get("text", ""))
    offer = qa("choose", "service")
    check("read the quest offer", offer.get("choices") == ["yes", "no"], offer.get("text", "")[:120])
    msg = qa("choose", "yes")
    check("answered yes, read the quest message", msg.get("window") == "DaggerfallMessageBox" and len(msg.get("text", "")) > 20, msg.get("text", "")[:120])
    qa("choose", "close")
    quests = qa("quests").get("quests", [])
    check("the quest is active", len(quests) == 1, json.dumps(quests))
    journal = qa("journal").get("journal", [])
    check("the quest is in the journal", any(quests and j["quest"] == quests[0]["name"] for j in journal), json.dumps(journal)[:160])
    qa("open", "journal")
    jw = wait_window(lambda w: w.get("window") == "DaggerfallQuestJournalWindow")
    check("the journal window shows it", any(j["text"][:20].split(":")[0] in jw.get("text", "") for j in journal), jw.get("text", "")[:120])
    qa("press", "escape")

    # 2. Use and drop inventory items.
    qa("open", "inventory")
    inv = wait_window(lambda w: "Inventory" in w.get("window", ""))
    check("inventory window", "Inventory" in inv.get("window", ""), " ".join(c for c in inv.get("choices", []) if c.startswith("item")))
    qa("choose", "use")
    used = qa("choose", "item Pistol")
    check("used an item", used.get("window") == "DaggerfallMessageBox", used.get("text", "")[:120])
    qa("choose", "close")
    before = qa("inventory").get("items", [])
    qa("choose", "right", "item Bullets")
    after = qa("inventory").get("items", [])
    check("dropped an item", any("Bullets" in i for i in before) and not any("Bullets" in i for i in after), f"{before} -> {after}")
    qa("press", "escape")

    # 3. A riddle, wrong then right.
    qa("riddle")
    qa("type", "two")
    qa("riddle")
    qa("type", "one")
    events = qa("events", quiet=True)
    answers = [e for e in events if e.get("event") == "riddle"] if isinstance(events, list) else []
    check("riddle: wrong refused, right accepted", [a.get("right") for a in answers][-2:] == [False, True], json.dumps(answers))

    # 4. Fast travel to Daggerfall, from the street.
    qa("teleport", "-127", "-77", "nan", "180")  # the guild hall's exit door, behind the arrival spot
    qa("use")
    check("left the guild hall", wait_map("DDT") is not None)
    qa("open", "travel")
    wait_window(lambda w: w.get("window") == "DaggerfallTravelMapWindow")
    qa("press", "enter")  # on the world map, Return opens the player's own region, where Find works
    w = wait_window(lambda w: "find" in w.get("choices", []))  # Find shows once the map is at the player's region
    check("travel map with Find", "find" in w.get("choices", []), json.dumps(w)[:200])
    qa("choose", "find")
    qa("type", "Daggerfall")
    w = wait_window(lambda w: "travel to" in w.get("text", ""))
    qa("choose", "yes")
    qa("choose", "begin")
    time.sleep(10)
    s = qa("stats")
    check("fast travelled to Daggerfall", s.get("place") == "Daggerfall", json.dumps(s))


def rest():
    """5. Rest an hour in Privateer's Hold. In town Daggerfall calls it illegal camping and sends guards, which ends the
    rest, so the dungeon is used; the monsters near its entrance are killed first (setup), or Daggerfall refuses."""
    qa("god")
    for t in qa("targets", "10"):
        if t["dist"] < 800:
            qa("kill", t["ref"])
    time.sleep(1)
    t0 = qa("stats").get("time", "")
    qa("open", "rest")
    wait_window(lambda w: w.get("window") != "none")
    w = qa("choose", "while")
    if w.get("input"):
        qa("press", "backspace")  # the box starts with 0
        w = qa("type", "1")
    t1 = qa("stats").get("time", "")
    check("rested an hour", t0[:2] != t1[:2] and "wake" in w.get("text", ""), f"{t0} -> {t1}; {w.get('text', '')[:60]}")
    qa("choose", "close")


if __name__ == "__main__":
    main()
