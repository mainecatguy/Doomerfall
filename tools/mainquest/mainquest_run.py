"""Main quest health run (mainquest 02): every main quest stage, started and checked in the paired game.

usage: mainquest_run.py table | build | assemble | run [STAGES] [--enter] | report [LOG] | newgame | check
table     no game: each of the 36 main quest scripts (_BRISIEN, S0000*), its world steps read from the script, and the
          Doomerfall status of each step (tools/quest_sweep/status.txt). Markdown on stdout.
build     this checkout's UZDoom, bridge and launcher into DoomDaggerfall-build/*-MQ_BUILD (default mainquest). Build
          Daggerfall Unity first (AGENTS.md, Building).
assemble  REVIEW gets those builds, this checkout's Daggerfall Unity player and doomerfall.pk3, and review/quests-full's
          generated data.
run       a fresh paired session on the City of Daggerfall's town map (MQ_TOWN), minimized, on quiet_run's private desktop. Daggerfall's
          -dfmainquesttest starts each stage in turn (STAGES: comma list, default all), logs where its places, people,
          foes and items went, and puts the quest state back. --enter also moves the player into each stage's dungeon
          the way the stage's own 'teleport pc' does, and Doom must arrive. Writes run/<name>-df.log, then the report.
          --steps also sets each stage's world tasks one by one (see `steps`; STEPS_EXTRA adds a few by hand; a token
          @_place_ moves into that dungeon, !Named_Person clicks that person) and logs what each did; after a stage
          moves the player, the rest run in a fresh session.
steps     no game: the tasks --steps sets for each stage.
report    the blockers list per stage from a run's Daggerfall log (default the last run), with evidence lines, merged
          with the table's static statuses. Markdown on stdout.
newgame   a real New Game through Daggerfall's character wizard into Privateer's Hold; reports the main quest stages
          Daggerfall started itself (_BRISIEN, S0000999).
check     E1M1 of DOOM.WAD with no bridge, stock and with DRLA (this run adds no engine change; a startup check).
"""
import argparse
import collections
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "quest_sweep"))
import quest_sweep  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\mainquest-run")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\quests-full")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
SUFFIX = os.environ.get("MQ_BUILD", "mainquest")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
TOWN = os.environ.get("MQ_TOWN", "DDT09183")  # the City of Daggerfall's generated town map
STALL = 300  # seconds with no test line: longer than a dungeon conversion plus a video
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")

TITLES = {
    "_BRISIEN": "Lady Brisienna", "S0000001": "Missing Prince", "S0000002": "Prince Helseth's Blackmail", "S0000003": "Freeing Medora",
    "S0000004": "Morgiah's Wedding", "S0000005": "Concern for Nulfaga", "S0000006": "Elysana's Robe", "S0000007": "The Werebeast",
    "S0000008": "Who Gets the Totem", "S0000009": "Elysana's Betrayal", "S0000010": "Stronghold of the Blades", "S0000011": "Barenziah's Book",
    "S0000012": "The Emperor's Courier", "S0000013": "Mynisera's Letters", "S0000015": "Lysandus' Revenge", "S0000016": "Journey to Aetherius",
    "S0000017": "Wayrest Painting", "S0000018": "Dust of Restful Death", "S0000020": "Orcish Treaty", "S0000021": "Lich's Soul",
    "S0000022": "Lysandus' Revelation", "S0000500": "Lord K'avar Part II", "S0000501": "Lord K'avar Part III", "S0000502": "Former Student Part II",
    "S0000503": "Former Student Part III", "S0000977": "Curse of Daggerfall", "S0000988": "Mantella Revealed", "S0000999": "Main Quest Backbone",
}
# Steps that only touch Daggerfall's own state (quest flags, time, messages) are not world steps.
STATE_ONLY = ("Daggerfall", "")


def stages():
    names = sorted(f[:-4] for f in os.listdir(quest_sweep.QUESTS) if f.endswith(".txt") and (f.startswith("S0000") or f == "_BRISIEN.txt"))
    return ["_BRISIEN"] + [n for n in names if n != "_BRISIEN"]


def world_steps(name):
    """(key, count, status, note) for every non-state command of the stage, and its Place lines."""
    counts = collections.Counter()
    for line in quest_sweep.qbn_lines(name):
        for key, rx in quest_sweep.RULES:
            if rx.search(line):
                counts[key] += 1
                break
    steps = []
    for key, n in counts.items():
        status, note = quest_sweep.STATUS.get(key, ("?", ""))
        if status == "supported" and note.startswith(STATE_ONLY[0]):
            continue
        steps.append((key, n, status, note))
    places = [l for l in quest_sweep.qbn_lines(name) if l.startswith("place ") and " npc " not in l and " item " not in l and " foe " not in l]
    return sorted(steps, key=lambda s: {"stuck": 0, "stand-in": 1, "?": 2}.get(s[2], 3)), places


HEADER = re.compile(r"^(?:(_[\w.]+_)\s+task:|variable\s+(_[\w.]+_)|[A-Za-z]\w*\s+(_[\w.]+_))\s*$")
WORLD = re.compile(r"^(clicked |toting |killed |dropped |when pc (enters|exits) |level \S+ completed)", re.I)
# Steps no world event sets, added by hand (^ = before the world tasks): S0000016 goes on when Doom's type 31 record in
# Mantellan Crux sets FinishedMantellanCrux; S0000022's Medora refuses until its 30 day clock has run out. The
# backbone's "when Prince_Lhotun is available" is true only in the tick the player clicks him (WhenNpcIsAvailable), so
# setting it does not hold; the test clicks him instead (!Prince_Lhotun), which opens the gate to S0000001.
STEPS_EXTRA = {"S0000016": "_S.01_", "S0000022": "^_S.00_", "S0000999": "!Prince_Lhotun"}
PROMPT = re.compile(r"^prompt \S+ yes (\S+) no ", re.I)
PC_AT = re.compile(r"\bpc at (?:any )?\w+ set ([\w.]+)", re.I)


def world_tasks(name):
    """The stage's tasks a world event sets (the player clicking a person or item, delivering, killing, dropping,
    arriving at a place), in script order: what --steps sets one by one. Injured-foe tasks (a line said on the first
    hit) and timer, variable and 'when' tasks are left to the quest machine."""
    text = (Path(quest_sweep.QUESTS) / f"{name}.txt").read_text(encoding="latin-1")
    text = text[text.find("\nQBN:") + 5:]
    current, found, accept, ending = None, [], [], set()
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("--"):
            continue
        m = HEADER.match(line)
        if m and not raw[:1].isspace():
            current = next(g for g in m.groups() if g)
            continue
        if re.match(r"end quest\b", line, re.I) and current:
            ending.add(current)
        offer = PROMPT.search(line)  # the stage's Yes/No offer: the test closes the box, so it answers Yes by setting it
        if offer and offer.group(1) not in accept:
            accept.append(offer.group(1))
        target = PC_AT.search(line)
        task = target.group(1) if target else (current if WORLD.match(line) else None)
        if task and task not in found:
            found.append(task)
    # Steps that end the stage (a failure or other branch) go last, so the main path is played first.
    return accept + [t for t in found if t not in ending and t not in accept] + [t for t in found if t in ending and t not in accept]


def table():
    quest_sweep.load_status(str(REPO / "tools" / "quest_sweep" / "status.txt"))
    print("| Stage | Title | Places | World steps (status) | Static concerns |")
    print("|---|---|---|---|---|")
    for name in stages():
        steps, places = world_steps(name)
        concerns = [f"{k} ({s})" for k, _, s, _ in steps if s != "supported"]
        place_text = "; ".join(re.sub(r"^place (\S+) ", r"\1 ", p) for p in places) or "-"
        step_text = ", ".join(f"{k} x{n}" for k, n, s, _ in steps if s == "supported") or "-"
        print(f"| {name} | {TITLES.get(name, 'untitled')} | {place_text} | {step_text} | {'; '.join(concerns) or '-'} |")


def build():
    for src, part in (("UZDoom", "uzdoom"), ("bridge", "bridge"), ("launcher", "launcher")):
        out = BUILD / f"{part}-{SUFFIX}"
        subprocess.check_call(["cmake", "-S", str(REPO / src), "-B", str(out), "-G", "Visual Studio 18 2026", "-A", "x64"], stdout=subprocess.DEVNULL)
        subprocess.check_call(["cmake", "--build", str(out), "--config", "Release", "--parallel", "6"], stdout=subprocess.DEVNULL)
    print("built", SUFFIX)


def assemble():
    sys.path.insert(0, str(REPO / "scripts" / "play"))
    argv, sys.argv[:] = sys.argv[:], sys.argv[:1]
    import install  # noqa: E402  (only for its registry isolation)
    sys.argv[:] = argv
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", SOURCE / "uzdoom"), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*_BackUpThisFolder_ButDontShipItWithYourGame", "PortableAppdata"))
    release = BUILD / f"uzdoom-{SUFFIX}" / "Release"
    shutil.copy2(release / "uzdoom.exe", REVIEW / "uzdoom" / "uzdoom.exe")
    for pk3 in release.glob("*.pk3"):
        shutil.copy2(pk3, REVIEW / "uzdoom" / pk3.name)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / f"bridge-{SUFFIX}" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    if not (REVIEW / "data").exists():
        shutil.copytree(SOURCE / "data", REVIEW / "data")
    shutil.copy2(BUILD / f"launcher-{SUFFIX}" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    for pk3 in ("dfitems.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(SOURCE / pk3, REVIEW / pk3)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    (REVIEW / "play" / "saves").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE / "play" / "saves" / "save18.zds", REVIEW / "play" / "saves" / "save18.zds")
    print("assembled", REVIEW)


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def run(name, which, enter, timeout):
    runs = REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REVIEW / "play" / "saves" / "save18.zds", saves / "bugged.zds")  # a fresh copy each run
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    # A fresh session on the town map (as quest_parse.py --map): -dfflow on both sides or neither. The Bugged save is
    # not used: with this build Doom stays frozen on its load (sync never engages), so Doom could not follow a move.
    uz = ["-noactivate", "-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+map", TOWN]
    if enter or os.environ.get("MQ_SET"):  # dungeon guards and step foes can kill the player, and a dead player stops every later move
        uz.append("+god")
    df = ["-dfsynctest", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360",
          "-dfmainquesttest", which] + (["-dfmainquestenter"] if enter else []) \
        + (["-dfmainquestset", os.environ["MQ_SET"]] if os.environ.get("MQ_SET") else [])  # e.g. S0000022:_S.05_ (its video task)
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    start = time.time()
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    seen, quiet_since = 0, time.time()
    while time.time() < end and proc.poll() is None:
        time.sleep(1)
        text = read(df_log)
        if "mainquesttest: done" in text:
            reason = "test finished"
            break
        lines = text.count("mainquesttest: ")
        if lines != seen:
            seen, quiet_since = lines, time.time()
        elif seen and time.time() - quiet_since > STALL:  # the test stopped (see Daggerfall's Player.log for an exception)
            reason = f"stalled: no test line for {STALL} s"
            break
        if any(k in read(console) for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print(f"stopped: {reason} after {time.time() - start:.0f} s; log {df_log}")
    (runs / "last.txt").write_text(str(df_log))
    return df_log


def resume(name, which, df_log, timeout):
    """A step that moves the player (a stage's own teleport) leaves later stages starting from another region, where
    their remote places pick other sites or none. After such a stage, the rest run in a fresh session from the town.
    The run's log is then the first session up to that stage's end, followed by the next session's."""
    chosen = stages() if which == "all" else which.split(",")
    text, part = read(df_log), 1
    while True:
        moved = next((s for s in chosen if re.search(rf"mainquesttest: {re.escape(s)} step \S+ quest move: hold released", text)), None)
        rest = chosen[chosen.index(moved) + 1:] if moved else []
        if not rest:
            break
        end = re.search(rf"^.*mainquesttest: {re.escape(moved)} end \(.*$", text, re.M)
        kept = text[:end.end()] + "\n" if end else text
        print(f"{moved} moved the player: {len(rest)} later stage(s) in a fresh session")
        part += 1
        text = kept + read(run(f"{name}-{part}", ",".join(rest), False, timeout))
        chosen = rest
        df_log.write_text(text)
    (REVIEW / "run" / "last.txt").write_text(str(df_log))
    return df_log


def report(df_log):
    """Blockers per stage: a stage blocks when it does not start, a place resolves nowhere, a dungeon place has no quest
    markers, its own dungeon cannot be entered by Doom, or its script uses a command marked stuck."""
    quest_sweep.load_status(str(REPO / "tools" / "quest_sweep" / "status.txt"))
    lines = [l.split("mainquesttest: ", 1)[1] for l in read(df_log).splitlines() if "mainquesttest: " in l]
    by_stage = collections.defaultdict(list)
    for l in lines:
        by_stage[l.split(" ", 1)[0]].append(l)
    # Doom's side of each stage's move: the hold also ends when Doom reports a failure, so look for its arrival.
    arrived, moving, since = {}, None, 0.0
    for l in read(df_log).splitlines():
        m = re.search(r"^([\d.]+) mainquesttest: (\S+) enter \S+ \(", l)
        if m:
            moving, since = m.group(2), float(m.group(1))
        elif moving and "position sync released, Doom arrived" in l and moving not in arrived:
            arrived[moving] = float(l.split()[0]) - since
    done = any(l == "done" for l in lines)
    print(f"Run log: {df_log} ({'finished' if done else 'DID NOT FINISH'})\n")
    print("| Stage | Title | Started | Places | Entered by Doom | Blockers |")
    print("|---|---|---|---|---|---|")
    total, blocked, steps_rows = 0, [], []
    count = next((int(l.split()[0]) for l in lines if " stage(s), enter " in l), len(stages()))
    chosen = stages() if count >= len(stages()) else [n for n in stages() if n in by_stage]
    for name in chosen:
        got = by_stage.get(name, [])
        steps, _ = world_steps(name)
        blockers = [f"script uses '{k}' ({s}: {n})" for k, _, s, n in steps if s == "stuck"]
        started = next((l for l in got if " started: " in l), None)
        fail = next((l for l in got if "START FAIL" in l or "REPORT FAIL" in l), None)
        places = [l for l in got if " place " in l]
        enter = next((l for l in got if " enter result: " in l), None)
        if not got:
            blockers.append("not reached in this run")
        elif fail:
            blockers.append(fail.split(" ", 1)[1])
        for p in places:
            m = re.search(r"place (\S+): (\w+) ([^,]*), map (-?\d+), spawn markers (\d+), item markers (\d+)", p)
            if not m:
                continue
            sym, kind, where, _, spawn, items = m.groups()
            if kind == "None" or where.strip("/") == "":
                blockers.append(f"{sym} resolves to no site")
            elif kind == "Dungeon" and spawn == "0" and items == "0":
                blockers.append(f"{sym} ({where}) has no quest markers")
        entered = bool(enter) and "inside dungeon True" in enter and name in arrived
        if enter and not entered:
            blockers.append("Doom did not arrive: " + enter.split("enter result: ", 1)[1])
        if entered and arrived[name] > 60:
            blockers.append(f"warning, not a blocker: Doom took {arrived[name]:.0f} s to arrive (runtime conversion)")
        # --steps: a step blocks when its task is missing, Daggerfall logs an error, a video never closes, or Doom never
        # finishes a quest move the step made.
        step_lines = [l for l in got if " step " in l or " steps settle" in l]
        for l in step_lines:
            if re.search(r"SET FAIL|MOVE FAIL| ERROR |VIDEO STILL OPEN|QUEST MOVE STILL HELD", l):
                blockers.append(l.split(" ", 1)[1][:200])
        if step_lines:
            steps_rows.append((name, step_lines))
        total +=bool([b for b in blockers if not b.startswith("warning")])
        if [b for b in blockers if not b.startswith("warning")]:
            blocked.append(name)
        place_text = "; ".join(re.sub(r"^\S+ place (\S+): (\w+) ([^,]*),.*$", r"\1 \2 \3", p) for p in places) or "-"
        enter_text = "-" if not enter else (f"yes, {arrived[name]:.0f} s" if entered else "NO")
        print(f"| {name} | {TITLES.get(name, 'untitled')} | {'yes' if started else 'NO'} | {place_text} | {enter_text} | {'; '.join(blockers) or '-'} |")
    if steps_rows:
        print("\n### Steps (each task set as its world event would; how the player reaches it is not tested here)\n")
        print("| Stage | Step | What it did |")
        print("|---|---|---|")
        for name, rows in steps_rows:
            for l in rows:
                m = re.match(r"\S+ steps? (\S+) (.*)$", l)
                if m and not m.group(2) == "set":
                    print(f"| {name} | {m.group(1)} | {m.group(2)[:220].replace('|', '/')} |")
    print(f"\nStages with a blocker: {total} of {len(chosen)}")
    known = {l.split()[0] for l in read(HERE / "baseline.txt").splitlines() if l.strip() and not l.startswith("#")}
    new = [n for n in blocked if n not in known]
    print("New blockers (not in tools/mainquest/baseline.txt): " + (" ".join(new) if new else "none"))
    gone = sorted(known & set(chosen) - set(blocked))
    if gone:
        print("Baseline stages that no longer block (update baseline.txt): " + " ".join(gone))
    return len(new) + (0 if done else 1)


# The New Game play, after Daggerfall has started _BRISIEN and the backbone in Privateer's Hold: the letter's task, meeting
# Lady Brisienna, the backbone's level 5 gate (which starts S0000001 the way the game does), then S0000001's main path:
# accept, the Underking's agent in the tavern, into the crypt (a quest move Doom follows), the death certificate, and
# delivering it to Prince Lhotun. Setting a task stands in for how the player reaches it (walk, talk, level up).
NEWGAME_PLAY = "_BRISIEN:_invitepc_+_meetladyb_;S0000999:_S.15_+!Prince_Lhotun;S0000001:yes+_S.14_+@_ukcrypt_+_S.10_+_S.00_"


def newgame():
    """A real New Game (tools/new_game/run_new_game.py makes a character through Daggerfall's wizard and arrives in
    Privateer's Hold), then -dfmainquesttest running reports the main quest stages Daggerfall itself started."""
    play = os.environ.get("MQ_SET") or NEWGAME_PLAY
    cmd = [sys.executable, QUIET, "--timeout", "420", "--", sys.executable, str(REPO / "tools" / "new_game" / "run_new_game.py"), "create",
           "--review", str(REVIEW), "--inside-quiet", "--drla", "--dfu-flag", "-dfmainquesttest", "--dfu-flag", "running",
           "--dfu-flag", "-dfmainquestset", "--dfu-flag", play, "--uz-flag", "+god", "--wait-df", "mainquesttest: done", "--limit", "400"]  # god: a level 1 character in the crypt
    code = subprocess.call(cmd)
    log = REVIEW / "test-run" / "create-df.log"
    print(f"new game run exit {code}; log {log}")
    for line in read(log).splitlines():
        if "mainquesttest: " in line:
            print(line.split("mainquesttest: ", 1)[1][:300])


def check():
    """E1M1 startup with no bridge, stock and with DRLA: exit code 1337 is a clean -norun start."""
    exe = BUILD / f"uzdoom-{SUFFIX}" / "Release" / "uzdoom.exe"
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        cmd = [sys.executable, QUIET, "--timeout", "60", "--", str(exe), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(REVIEW / f"check-{label}.ini"),
               "-norun", "-nosound", "-stdout", "+map", "E1M1"] + (["-file"] + mods if mods else [])
        code = subprocess.call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"E1M1 {label}: exit {code} ({'ok' if code == 1337 else 'FAIL'})")


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("table", "steps", "build", "assemble", "run", "report", "newgame", "check"))
ap.add_argument("arg", nargs="?")
ap.add_argument("--enter", action="store_true", help="also move into each stage's dungeon and require Doom to arrive")
ap.add_argument("--name", default="mq")
ap.add_argument("--timeout", type=int, default=0, help="seconds; default 300, or 2400 with --enter")
ap.add_argument("--set", help="tasks to set after a stage starts, e.g. S0000022:_S.05_ (its video task); with --steps, these come after the stage's world tasks")
ap.add_argument("--steps", action="store_true", help="after each stage starts, set its world tasks one by one (world_tasks) and log what each did")
args = ap.parse_args()
if args.steps:
    chosen = stages() if (args.arg or "all") == "all" else args.arg.split(",")
    extra = dict(STEPS_EXTRA, **dict(p.split(":", 1) for p in (args.set or "").split(";") if ":" in p))
    def plan(s):
        more = [t for t in extra.get(s, "").split("+") if t]
        return [t[1:] for t in more if t.startswith("^")] + world_tasks(s) + [t for t in more if not t.startswith("^")]
    args.set = ";".join(f"{s}:{'+'.join(plan(s))}" for s in chosen if plan(s))
if args.set:
    os.environ["MQ_SET"] = args.set
if args.command == "steps":
    for s in stages():
        print(s, " ".join(world_tasks(s)) or "-")
    sys.exit(0)
if args.command == "table":
    table()
elif args.command == "build":
    build()
elif args.command == "assemble":
    assemble()
elif args.command == "run":
    timeout = args.timeout or (2400 if args.enter or args.steps else 300)
    log = run(args.name, args.arg or "all", args.enter, timeout)
    if args.steps:
        log = resume(args.name, args.arg or "all", log, timeout)
    sys.exit(1 if report(log) else 0)
elif args.command == "report":
    sys.exit(1 if report(Path(args.arg) if args.arg else Path(read(REVIEW / "run" / "last.txt").strip())) else 0)
elif args.command == "newgame":
    newgame()
else:
    check()
