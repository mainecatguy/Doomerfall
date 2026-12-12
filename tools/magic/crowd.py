"""Magic 6 (spells on enemies) in a paired run with both real games on quiet_run's private desktop.

usage: crowd.py assemble | run | report | check
run: outside Privateer's Hold with DRLA. Daggerfall's -dfcrowdtest logs the price table and the effect editor, gives six
  test spells on enemies and arms them one by one; DoomerfallCrowdTest.zs (+set dd_crowdtest 1) spawns a DRLA pack for each
  step, sends the cast key, pokes the monsters and logs what it sees. Steps: 1 Paralyze (3 nearest in 10 m, 4 s; a boss
  at half, a stand-in titan immune), 2 Silence (8 in 10 m, 5 s), 3 Pacify (8 s; the player's hit wakes one, a
  monster's hit does not), 4 Charm (2 nearest, 10 s; the pack's hit keeps it, the player's ends it), 5 Paralyze at range
  (2 nearest the bolt's landing within 4 m, 3 s), 6 Paralyze by touch (1 nearest within 2 m, 3 s) with a monster in punch
  reach ahead, 7 the cast key recasts it with nothing in reach (it lands at punch reach ahead).
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, and -norun.
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\magic6"))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
# The owner's Paralyze price table: enemies, seconds, radius, magicka at skill 0, at skill 100.
TABLE = [(1, 5, 2, "0.09", "0.04"), (1, 10, 2, "0.15", "0.08"), (1, 60, 2, "0.38", "0.19"), (3, 3, 5, "0.2", "0.1"), (5, 3, 6, "0.3", "0.15"),
         (5, 5, 6, "0.47", "0.23"), (5, 10, 8, "1.0", "0.5"), (10, 5, 10, "1.0", "0.5"), (10, 10, 10, "2.2", "1.1"), (15, 10, 15, "2.9", "1.4"),
         (20, 20, 15, "5.0", "2.5"), (30, 10, 15, "4.2", "2.1"), (30, 30, 20, "8.2", "4.1"), (60, 10, 20, "6.5", "3.2"), (60, 60, 20, "19", "9.5"),
         (100, 60, 20, "26", "13")]


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    # The magic review folder's layout, with this run's builds (tools/magic/magic.py assemble does the copying).
    subprocess.check_call([sys.executable, str(HERE / "magic.py"), "assemble"])
    import shutil
    if REVIEW.exists():
        shutil.rmtree(REVIEW)
    shutil.copytree(Path(os.environ.get("DD_MAGIC_BASE", r"D:\dev\DoomDaggerfall-loop\review\magic")), REVIEW, ignore=shutil.ignore_patterns("run", "run-check", "play"))
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    """play.bat: magic 1's demo launch with Daggerfall's -dfcrowdtest in demo mode (the five test spells, once)."""
    text = (REVIEW / "play.bat").read_text()
    launch = [l for l in text.splitlines() if l.startswith("start ")][0]
    launch = launch.replace('--dfu-arg -dfmagictest --dfu-arg "%HERE%play\\magic.log" --dfu-arg demo',
                            '--dfu-arg -dfcrowdtest --dfu-arg "%HERE%play\\crowd.log" --dfu-arg demo')
    assert "-dfcrowdtest" in launch
    head = [
        "@echo off",
        "rem Magic 6: spells on enemies. Starts outside Privateer's Hold with DRLA. A second after the game starts, a test hook gives",
        "rem you a spellbook with six spells on enemies and full magicka:",
        "rem   Test Paralyze (3 nearest within 10 m, 4 s, around you)    Test Silence (8 within 10 m, 5 s)",
        "rem   Test Touch Paralyze (the nearest within 2 m of the monster you touch, or of the spot a punch's reach ahead, 3 s)",
        "rem   Test Pacify (8 within 10 m, 8 s)    Test Charm (2 nearest, 10 s)    Test Range Paralyze (2 nearest where the bolt lands, 4 m, 3 s)",
        "rem Walk into Privateer's Hold (the dungeon door is close by) to find monsters. Press Backspace for the spellbook and double",
        "rem click a spell to cast it; X casts your last spell again. Costs are fractions of a point of magicka. Pack leaders get half",
        "rem the seconds. Paralyzed monsters freeze, silenced ones do not shoot, pacified ones idle until you hit them, charmed ones",
        "rem fight their pack until you hurt them. The Mages Guild spellmaker shows the Seconds / Enemies / Radius rows and the costs.",
        "rem Rebind the keys in Options, Customize Controls, Doomerfall Controls.",
    ]
    rest = [l for l in text.splitlines() if not l.startswith("rem ") and l != "@echo off" and not l.startswith("start ")]
    (REVIEW / "play.bat").write_text("\r\n".join(head + rest + [launch]) + "\r\n")


def run():
    d = REVIEW / "run"
    d.mkdir(parents=True, exist_ok=True)
    uz_log, df_log, console, launcher, views = d / "uz.log", d / "df.log", d / "log-crowd.txt", d / "launcher.log", d / "crowd.log"
    for p in (uz_log, df_log, console, launcher, views):
        p.unlink(missing_ok=True)
    (d / "crowd.cfg").write_text("set dd_crowdtest 1\n")
    uz = ["-noactivate", "-config", str(d / "uz.ini"), "-savedir", str(d / "saves"), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", "crowd", "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "DDT07154", "+exec", str(d / "crowd.cfg")]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfcrowdtest", str(views), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    command = [sys.executable, QUIET, "--timeout", "260", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(d), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 250
    try:
        while time.time() < end and proc.poll() is None:
            c = read(console)
            if "DFCCTEST done" in c or any(k in c for k in FATAL) or "error " in read(views):
                time.sleep(2)
                break
            time.sleep(1)
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    report()


def steps(c):
    """The console log cut into the test's steps."""
    out, cur = {}, None
    for line in c.splitlines():
        m = re.search(r"DFCCTEST step (\d)", line)
        if m:
            cur = int(m.group(1))
            out[cur] = []
        elif "DFCCTEST done" in line:
            cur = None
        elif cur:
            out[cur].append(line)
    return out


def starts(lines, effect):
    return {int(t): (int(tics), float(d), int(r)) for t, tics, d, r in re.findall(rf"DFCC start {effect} \S+ tid (\d+) tics (\d+) dist ([\d.]+) rank (\d)", "\n".join(lines))}


def ends(lines, effect):
    return {int(t): (int(after), reason) for t, after, reason in re.findall(rf"DFCC end {effect} \S+ tid (\d+) after (\d+) reason (.+)", "\n".join(lines))}


def report():
    d = REVIEW / "run"
    v, c, df = read(d / "crowd.log"), read(d / "log-crowd.txt"), read(d / "df.log")
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    # Spellmaker: the price table from the cost formula, and the effect editor.
    got = {(int(e), int(s), int(r)): (float(a), float(b)) for e, s, r, a, b in re.findall(r"table (\d+) (\d+) (\d+): ([\d.]+) ([\d.]+)", v)}
    bad = []
    for e, s, r, a, b in TABLE:
        # One unit of the table's last digit: the owner's table rounds 2.8465 (15, 10, 15) up to 2.9.
        tol = lambda t: 10 ** -(len(t.split(".")[1]) if "." in t else 0) + 1e-9
        ga, gb = got.get((e, s, r), (-1, -1))
        if abs(ga - float(a)) > tol(a) or abs(gb - float(b)) > tol(b):
            bad.append((e, s, r, ga, a, gb, b))
    case(len(got) == len(TABLE) and not bad, f"the cost formula gives the owner's table, 16 rows at skill 0 and 100 (mismatches {bad})")
    ed = re.search(r"editor Paralyze 5 enemies 10 s 8 m: cost '([^']*)' labels '([^']*)' radius max spinner (\w+)", v)
    case(ed and ed.group(2) == "Seconds Enemies Radius" and ed.group(3) == "hidden" and re.fullmatch(r"\d+\.\d\d", ed.group(1) or ""),
         f"the effect editor relabels its sliders, shows one radius and a fractional cost ({ed and ed.group(0)})")
    sb = re.findall(r"spellbook (Test [^:]+): (\S+)", v)
    case(len(sb) == 6 and all("." in x for _, x in sb), f"the spellbook lists fractional costs ({sb})")
    casts = re.findall(r"magic: crowd cast (\d+) '([^']+)' (.*?), (around the caster|at range|by touch), cost ([\d.]+), magicka ([\d.]+)", df)
    case(len(casts) >= 7 and all(0 < float(x[4]) < 5 for x in casts), f"seven crowd casts from the cast key, each costing a fraction ({[(x[1], x[4], x[5]) for x in casts]})")
    pools = [float(x[5]) for x in casts]
    case(any(abs(p - round(p)) > 0.001 for p in pools), f"the magicka pool holds fractions after a cast ({pools})")

    st = steps(c)
    # Step 1: Paralyze, 3 nearest in 10 m for 4 s; tid 3 is a boss (half), tid 4 immune; tid 16 out of range.
    # Distances are Doom's splash distance (goal magic 09): square, to the monster's edge, so the diagonal ones are nearer.
    s1 = st.get(1, [])
    p = starts(s1, "paralyze")
    e = ends(s1, "paralyze")
    case(set(p) == {3, 5, 6} and "DFCC immune paralyze" in "\n".join(s1) and "tid 4 " in "\n".join(l for l in s1 if "immune" in l),
         f"Paralyze: the 3 nearest eligible (tids 3, 5, 6), the immune stand-in titan (tid 4) skipped ({sorted(p)})")
    case(p.get(3, (0,))[0] == 70 and p.get(5, (0,))[0] == 140 and p.get(6, (0,))[0] == 140, f"Paralyze: 4 s, the boss 2 s ({p})")
    case(all(abs(e.get(t, (0, ""))[0] - p[t][0]) <= 2 and e[t][1] == "time" for t in p) and len(e) == 3, f"Paralyze ends on time ({e})")
    case("DFCCTEST player hurt tid 5, paralyzed 1" in c and not any("DFCCTEST paralyzed tid" in l and "moved" in l for l in s1), "Paralyze: damage does not end it, and paralyzed monsters never move")
    # Step 2: Silence (touch) on all 6 eligible in range.
    s2 = st.get(2, [])
    p, e = starts(s2, "silence"), ends(s2, "silence")
    stopped = len([l for l in s2 if "DFCC silence removed" in l or "DFCC silence stopped" in l])
    live = [l for l in s2 if re.search(r"DFCCTEST missile .* silenced 1", l)]
    after = [l for l in s2 if re.search(r"DFCCTEST missile .* silenced 0", l)]
    case(set(p) == {3, 5, 6, 7, 8, 9} and p[3][0] == 87 and all(p[t][0] == 175 for t in p if t != 3), f"Silence: 6 in range for 5 s, the boss half ({p})")
    # A silenced monster can die to its pack's infighting first; every one still alive ends at its own tic.
    timed = {t: x for t, x in e.items() if x[1] == "time"}
    case(len(e) == 6 and all(x[1] in ("time", "death") for x in e.values()) and len(timed) >= 4 and all(abs(x[0] - p[t][0]) <= 2 for t, x in timed.items()),
         f"Silence ends on time ({e})")
    case(not live, f"Silence: no missile from a silenced monster flies ({len(live)} flew; {stopped} ranged attacks stopped; {len(after)} missiles after it ended)")
    # Step 3: Pacify, all 6 eligible; tid 5 hit by the player wakes; tid 6 hit by tid 8 stays.
    s3 = st.get(3, [])
    p, e = starts(s3, "pacify"), ends(s3, "pacify")
    case(set(p) == {3, 5, 6, 7, 8, 9}, f"Pacify: 6 in range ({sorted(p)})")
    case(e.get(5, (0, ""))[1] == "player hit" and e.get(6, (0, ""))[1] == "time" and sum(1 for x in e.values() if x[1] == "player hit") == 1,
         f"Pacify breaks only on the monster the player hits ({e})")
    case(all(abs(e[t][0] - p[t][0]) <= 2 for t in e if e[t][1] == "time") and p.get(3, (0,))[0] == 140, f"Pacify: 8 s, the boss 4 s ({ {t: (p[t][0], e.get(t)) for t in p} })")
    # Step 4: Charm the 2 nearest eligible (tids 3, 5).
    s4 = st.get(4, [])
    p, e = starts(s4, "charm"), ends(s4, "charm")
    # By the splash distance tid 6 (6 m on a diagonal, 107 units) is nearer than tid 5 (5 m straight, 130 units).
    case(set(p) == {3, 6} and p[3][0] == 175 and p[6][0] == 350, f"Charm: the 2 nearest, 10 s, the boss 5 s ({p})")
    case("DFCC charm" in "\n".join(s4) and not any("targets the player" in l for l in s4), "Charm: hunts its pack and never targets the player")
    case("DFCCTEST pack hit charmed tid 6: charmed 1" in c and e.get(6, (0, ""))[1] == "player damage" and e.get(3, (0, ""))[1] in ("time", "death"),  # tid 3 may die to the pack it fights
         f"Charm breaks on the player's damage, not its pack's ({e})")
    # Step 5: Paralyze at range, 2 nearest the landing within 4 m, 3 s.
    sk = st.get(5, [])
    p, e = starts(sk, "paralyze"), ends(sk, "paralyze")
    landed = re.search(r"DFCC bolt landed at ([-\d]+),([-\d]+),([-\d]+)", "\n".join(sk))
    case(landed and len(p) == 2 and set(p) <= {115, 116, 117} and all(x[1] <= 120 for x in p.values()) and all(x[0] == 105 for x in p.values())
         and len(e) == 2, f"step 5: Paralyze at range centers where the bolt lands ({landed and landed.group(0)}; {p}; ends {e})")
    # Steps 6 and 7: Touch Paralyze (1 nearest within 2 m, 3 s). Step 6 lands on the monster in punch reach ahead (tid 122),
    # not the one nearer behind (123); step 7 (the cast key recasts) has nothing in reach and lands at punch reach (84
    # units) ahead, on tid 124, not 125 behind.
    s6, s7 = st.get(6, []), st.get(7, [])
    p6, p7 = starts(s6, "paralyze"), starts(s7, "paralyze")
    on = re.search(r"DFCC touch on \S+ tid (\d+)", "\n".join(s6))
    case(on and on.group(1) == "122" and set(p6) == {122} and p6[122][0] == 105, f"step 6: a touch lands on the monster in punch reach ({on and on.group(0)}; {p6})")
    reach = re.search(r"DFCC touch at reach \S+ dist ([\d.]+) hit (\d+)", "\n".join(s7))
    case(reach and abs(float(reach.group(1)) - 84) <= 1 and set(p7) == {124} and not re.search(r"DFCC touch on", "\n".join(s7)),
         f"step 7: a touch with nothing in reach lands at punch reach ahead ({reach and reach.group(0)}; {p7})")
    names = [x[1] for x in casts]
    by_touch = [x for x in casts if x[1] == "Test Touch Paralyze"]
    case(len(by_touch) >= 2 and all(x[3] == "by touch" for x in by_touch), f"the cast key recasts the last spell on enemies, a touch spell ({names})")

    for line in c.splitlines():
        if "Script error" in line or any(k in line for k in FATAL):
            print("uz", line[:200])
    for line in v.splitlines():
        if "error" in line:
            print("df", line[:300])
    print(f"RESULT crowd: {sum(results)} passed, {len(results) - sum(results)} failed")


def check():
    runs = REVIEW / "run-check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "60" if mods else "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(runs / f"check-{label}.ini"),
                   "-nosound", "-noautoload", "-skill", "3", "-file", *mods, str(REVIEW / "doomerfall.pk3"), *([str(REVIEW / "doomerfall-drla.pk3")] if mods else []),
                   "+logfile", f"check-{label}", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                   "+map", "E1M1", "+wait 35;netevent df_cast;wait 70;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lines = read(log).splitlines()
        print(label, "exit", code, "| lines", len(lines), "| E1M1", any("E1M1" in l for l in lines), "| DFCC lines", sum("DFCC" in l for l in lines),
              "| script errors", sum("Script error" in l for l in lines), "| fatal", sum(any(k in l for k in FATAL) for l in lines))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-file", str(REVIEW / "doomerfall.pk3"), "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
{"assemble": assemble, "run": run, "report": report, "check": check}[cmd]()
