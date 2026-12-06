"""Quest sweep (basic quests D): classify every command and condition of every enabled quest script.

Reads the quest scripts shipped with Daggerfall Unity, matches each QBN line against the quest actions and resource
declarations, and prints Markdown: one table of commands with their Doomerfall status and use counts, and the list of
quests that use a command marked stuck. Status is written by hand below (STATUS), from the code and the paired runs
of the basic quest cards; this script only counts.

    python tools/quest_sweep/quest_sweep.py > out.md
"""
import collections
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "daggerfall-unity-master", "Assets", "StreamingAssets")
QUESTS = os.path.join(ROOT, "Quests")
TABLES = os.path.join(ROOT, "Tables")

# (key, regex on the stripped, lower-cased line). First match wins, so specific forms come first.
RULES = [
    # Resource declarations
    ("Person (questor group)", r"^person \S+ group questor"),
    ("Person (named / face / group / faction)", r"^person "),
    ("Place remote/local dungeon", r"^place \S+ (remote|local) dungeon"),
    ("Place permanent", r"^place \S+ (random)?permanent"),
    ("Place remote/local building", r"^place \S+ (remote|local) "),
    ("Item", r"^item "),
    ("Foe", r"^foe "),
    ("Clock", r"^clock "),
    ("variable", r"^variable "),
    ("task header", r"^\S+ task:"),
    ("global set by a main quest dungeon action", r"^finishedmantellancrux "),
    ("global variable link", r"^[a-z]+ _\S+_$"),
    ("until ... performed (repeating task)", r"^until \S+ performed:"),
    # Conditions
    ("when task / and / or / not", r"^when (not )?\S+( (and|or) (not )?\S+)*$"),
    ("when pc enters/exits", r"^when pc (enters|exits)"),
    ("when skill level", r"^when skill "),
    ("when attribute level", r"^when attribute "),
    ("when repute with", r"^when repute "),
    ("when npc is available", r"^when \S+ is available"),
    ("daily from", r"^daily from"),
    ("pc at", r"^pc at "),
    ("clicked npc", r"^clicked (npc )?\S+( and at least \d+ gold.*| say \d+)?$"),
    ("clicked item", r"^clicked item "),
    ("clicked foe", r"^clicked foe "),
    ("toting item and clicked npc", r"^toting "),
    ("killed foe", r"^killed "),
    ("injured foe", r"^injured "),
    ("dropped item at place", r"^dropped "),
    ("use item do (item used)", r"^(use \S+ (do|saying)|\S+ used do )"),
    ("cast spell do", r"^cast \S+ spell do"),
    ("cast effect do", r"^cast \S+ effect do"),
    ("level completed", r"^level \S+ completed"),
    ("repute exceeds do", r"^repute with .* exceeds"),
    ("climate", r"^climate "),
    ("season", r"^season "),
    ("weather (condition)", r"^weather (?!.*(for|do))"),
    ("have item", r"^have \S+ set "),
    ("enemies (makenoise / clear / kill count)", r"^(enemies|kill )"),
    # Actions
    ("start timer / stop timer", r"^(start|stop) timer "),
    ("start task / setvar", r"^(start task|setvar) "),
    ("clear / unset task", r"^(clear|unset) "),
    ("end quest", r"^end quest"),
    ("start quest / run quest", r"^(start quest|run quest) "),
    ("log / remove log step", r"^(log|remove log step) "),
    ("say", r"^say "),
    ("prompt (yes/no)", r"^prompt (\d+|questoroffer) yes "),  # the line is lower-cased; "prompt QuestorOffer yes/no" is a yes/no prompt too
    ("prompt multi", r"^prompt "),
    ("give pc (reward)", r"^give pc "),
    ("give item to foe", r"^give item \S+ to "),
    ("get item", r"^get item "),
    ("take item from pc", r"^take "),
    ("place npc", r"^place npc "),
    ("place foe", r"^place foe "),
    ("place item", r"^place item "),
    ("create npc", r"^create npc \S+$"),
    ("create npc at", r"^create npc at "),
    ("create foe", r"^(create|send) (foe )?\S+ every "),
    ("hide npc", r"^hide npc "),
    ("restore npc", r"^restore (npc )?\S+$"),
    ("destroy npc", r"^destroy (npc )?\S+$"),
    ("mute npc", r"^mute npc "),
    ("add / drop face", r"^(add|drop) (foe )?\S+ face"),
    ("add / drop as questor", r"^(add|drop) \S+ as questor"),
    ("remove foe", r"^remove foe "),
    ("restrain foe", r"^restrain foe "),
    ("unrestrain foe", r"^unrestrain foe "),
    ("change foe team / infighting", r"^change foe "),
    ("cast spell on foe", r"^cast \S+ (spell|effect) on "),
    ("teleport pc / transfer pc", r"^(teleport pc|transfer pc)"),
    ("reveal location", r"^reveal "),
    ("change repute", r"^change repute "),
    ("legal repute", r"^legal repute "),
    ("make permanent", r"^make \S+ permanent"),
    ("make pc diseased", r"^make pc "),
    ("cure pc disease", r"^cure "),
    ("pay money", r"^pay "),
    ("train pc", r"^train pc "),
    ("play video", r"^play video "),
    ("play sound", r"^play sound "),
    ("play song", r"^play song "),
    ("weather (action)", r"^weather "),
    ("pick one of", r"^pick one of "),
    ("dialog link / add dialog", r"^(dialog link|add dialog) "),
    ("rumor mill", r"^rumor mill "),
    ("journal note", r"^journal "),
    ("spawn city guards", r"^spawn "),
    ("player crime", r"^(change pc crime|pc crime|set player crime)"),
    ("world update", r"^worldupdate "),
    ("cast effect do (action)", r"^cast "),
]
RULES = [(k, re.compile(p)) for k, p in RULES]

# key -> (status, note). supported: works in Doom today. stand-in: works the bare-bones way. stuck: can stop a quest.
# Keys missing here print as "?".
STATUS = {}


def load_status(path):
    """Status lines are kept in status.txt next to this script: key | status | note."""
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        key, status, note = (part.strip() for part in line.split("|", 2))
        STATUS[key] = (status, note)


def enabled_quests():
    names = []
    for table in ("QuestList-Classic.txt", "QuestList-DFU.txt"):
        for line in open(os.path.join(TABLES, table), encoding="latin-1"):
            line = line.strip()
            if not line or line.startswith("-") or line.startswith("schema") or line.startswith("#"):
                continue
            name = line.split(",")[0].strip()
            if os.path.exists(os.path.join(QUESTS, name + ".txt")):
                names.append(name)
    for f in sorted(os.listdir(QUESTS)):
        if f.endswith(".txt") and (f.startswith("S0000") or f in ("_BRISIEN.txt", "_TUTOR__.txt") or f.startswith("$")):
            names.append(f[:-4])
    seen, out = set(), []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def qbn_lines(name):
    text = open(os.path.join(QUESTS, name + ".txt"), encoding="latin-1").read()
    idx = text.find("\nQBN:")
    if idx < 0:
        return []
    out = []
    for raw in text[idx + 5:].splitlines():
        line = raw.split("--")[0].strip() if raw.strip().startswith("--") else raw.strip()
        if not line or line.startswith("-"):
            continue
        out.append(re.sub(r"\s+", " ", line.lower()))
    return out


def main():
    load_status(os.path.join(os.path.dirname(__file__), "status.txt"))
    quests = enabled_quests()
    uses = collections.Counter()
    users = collections.defaultdict(set)
    unknown = collections.Counter()
    for q in quests:
        lines = qbn_lines(q)
        # Derived: an item given to a foe that only 'create foe' spawns (outdoors that is one Imp, with no drop).
        created = {m.group(1) for l in lines for m in [re.match(r"^(?:create|send) (?:foe )?(\S+) every ", l)] if m}
        # A give right after 'take X from pc' is the foe robbing the player (the item is meant to be lost); only an
        # item the foe carries for the player to win back counts.
        # A give in a task that also restrains that foe is the same (the foe takes it and leaves).
        given, taken, task_gives, restrained = set(), set(), [], set()

        def close_task():
            given.update(foe for item, foe in task_gives if item not in taken and foe not in restrained)

        for l in lines:
            if l.endswith(" task:") or l.startswith("until ") or l.startswith("variable "):
                close_task()
                taken, task_gives, restrained = set(), [], set()
            m = re.match(r"^take (\S+) from pc", l)
            if m:
                taken.add(m.group(1))
            m = re.match(r"^restrain foe (\S+)", l)
            if m:
                restrained.add(m.group(1))
            m = re.match(r"^give item (\S+) to (\S+)", l)
            if m:
                task_gives.append((m.group(1), m.group(2)))
        close_task()
        killed = {m.group(1) for l in lines for m in [re.match(r"^killed (?:\d+ )?(\S+)", l)] if m}
        placed = {m.group(1) for l in lines for m in [re.match(r"^place foe (\S+)", l)] if m}
        if given & (created - placed):
            uses["item given to an ambush foe"] += 1
            users["item given to an ambush foe"].add(q)
        if killed & (created - placed):
            uses["killed ambush foe (needed)"] += 1
            users["killed ambush foe (needed)"].add(q)
        for line in lines:
            for key, rx in RULES:
                if rx.search(line):
                    uses[key] += 1
                    users[key].add(q)
                    break
            else:
                first = line.split(" ")[0]
                if "--unmatched" in sys.argv and first not in unknown:
                    print(f"UNMATCHED {q}: {line}")
                unknown[first] += 1
    print(f"Quests swept: {len(quests)}\n")
    print("| Command or condition | Status | Quests | Lines | Note |")
    print("|---|---|---|---|---|")
    order = {"stuck": 0, "stand-in": 1, "supported": 2}
    keys = [k for k, _ in RULES if uses[k]] + [k for k in ("item given to an ambush foe", "killed ambush foe (needed)") if uses[k]]
    keys.sort(key=lambda k: (order.get(STATUS.get(k, ("?",))[0], -1), -len(users[k])))
    for k in keys:
        status, note = STATUS.get(k, ("?", ""))
        print(f"| {k} | {status} | {len(users[k])} | {uses[k]} | {note} |")
    if unknown:
        print("\nUnmatched first words:", dict(unknown.most_common()))
    stuck = collections.defaultdict(list)
    for k in keys:
        if STATUS.get(k, ("?",))[0] == "stuck":
            for q in users[k]:
                stuck[q].append(k)
    print(f"\nQuests using a stuck command: {len(stuck)}\n")
    for q in sorted(stuck):
        print(f"- {q}: {', '.join(stuck[q])}")
    if "--users" in sys.argv:
        for k in keys:
            print(f"\n{k}: {' '.join(sorted(users[k]))}")


if __name__ == "__main__":
    main()
