"""QA bot CLI prototype: lets a text agent drive a paired Doomerfall session. Claude-run QA only (UZDoom -ddqa).

  qa.py assemble                 Build the session folder from a play folder and this branch's uzdoom build.
  qa.py start [--dungeon]        Start both games through the launcher, minimized, at Gothway Garden's Privateer's Hold
                                 door; --dungeon also presses Use on the door and waits until inside.
  qa.py start --solo <file>...   Start Doom alone (no Daggerfall) on MAP01 of the given converted dungeon files, for
                                 movement checks. Set DDQA_POINTS to that conversion's points.txt.
  qa.py <command> [args...]      Send one command to Doom and print its JSON reply. See work/notes/*-qa-bot.md.
                                 pos | actors [radius] [limit] [kind] | move_to x y [tolerance] [seconds] |
                                 fly_to x y z [tolerance] [seconds] | stop | use | god [on|off] |
                                 teleport x y [z|nan] [angle] | kill <ref or Daggerfall id> | con <console command>
  qa.py goto x y z [seconds]     Plan with nav.py over the dungeon's walk graph and walk there honestly, one move_to per
                                 waypoint, in this one call. Prints the plan and the outcome. Only when no walking
                                 route exists, it plans again with levitation links (fewest flights first) and flies
                                 those links with fly_to: the QA bot's own flight, standing in for Levitate until
                                 Doomerfall has it. Every flight is listed in the reply and in the run summary.
  Fight (god mode is setup: send `god` first; see work/notes/20261204-020211.md):
  qa.py guns [filter|held] [limit] [offset]   Loaded gun classes (DRLA's start with RL), or the ones held.
  qa.py equip <gun>              Setup: give the gun with full ammo and switch to it (pos shows gun and ammo).
  qa.py targets [n]              Nearest living monsters: ref, class, hp, dist, sight (1 = in line of sight).
  qa.py fight <ref> [seconds]    Lock on and fire the gun at it until it dies, is out of sight 3 s, or time ends. Blocks.
                                 Reply: result (killed|lost|timeout|gun_changed|gone|died), dmg and hits on the target,
                                 other_dmg, kills, ammo_used. (attack <ref> [seconds] [aim] is the same without waiting.)
  qa.py hunt [seconds]           fight the nearest monster in sight, then the next, until none is in sight.
  qa.py damage [reset]           Damage the player's attacks dealt this session, by gun: hits, dmg, kills, min, max.
  qa.py spawn <monster> [dist]   Setup: a test monster (class as named, no replacement) in front of the player.
  qa.py errors                   Problem lines in Doom's logs (VM aborts, script errors) and any fatal error.
  qa.py summary                  Print the run summary (setup commands used, and every place the bot flew) and write it
                                 to the session's qa/summary.txt.
  qa.py wait <job> [seconds]     Block until a job (the id move_to returned) finishes; prints its result.
  Daggerfall (its own -ddqa reader, DoomerfallQaTest.cs; replies are short JSON):
  qa.py window                   The open Daggerfall window: {window, text, choices, input}. "none" at the HUD.
  qa.py choose <n|label>         Pick a choice (number from 1, or its label or a unique part of it). Buttons are clicked
                                 through Doom's forwarded mouse; list rows and inventory items are picked directly.
                                 Replies with the window that follows. In the inventory: `choose use` then
                                 `choose <item>` uses it; `choose right <item>` right-clicks it, which drops it.
  qa.py type <text>              Type into the window's text box (riddles, hours to rest, place names), then Return.
  qa.py press <key>              enter, escape, space, backspace, arrows, pageup/pagedown, a letter or digit.
  qa.py open <what>              Press the player's key for a Daggerfall screen: travel, rest, inventory, journal,
                                 character, map, spellbook, status, transport, skills (Doom's netevent bindings).
  qa.py quests | journal | inventory | stats   Active quests; journal entries; carried items; hp, gold, place, time.
  qa.py riddle [index]           Setup: Daggerfall's riddle box for action text 5400+index (default 6, answer "one").
  qa.py doors [kind]             Town building doors here (Gothway Garden): n, kind (Temple, GuildHall, Tavern...).
  qa.py door <n|kind>            Setup: teleport to the front of that building door, facing it. Then `use` enters.
  qa.py events                   Print the events written since the session started.
  qa.py quit                     End the session.

Every command and reply is kept in the session's inbox.txt and outbox.jsonl, so a run can be replayed.
"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SESSION = Path(os.environ.get("DDQA_SESSION", r"D:\dev\DoomDaggerfall-loop\review\qabot-fight"))
# The play folder's launcher and Daggerfall must share this branch's bridge layout (else attach error -5).
PLAY = Path(os.environ.get("DDQA_PLAY", r"D:\dev\DoomDaggerfall-loop\review\batch27-stage"))  # uzdoom, dfu, data, pk3s, launcher
BUILD = Path(os.environ.get("DDQA_BUILD", r"D:\dev\DoomDaggerfall-build\uzdoom-qabot\Release"))
DFU_EXTRA = os.environ.get("DDQA_DFU_ARGS", "").split()  # Extra Daggerfall arguments, e.g. a test flag (gunsweep.py).
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
DRLA = [Path(r"D:\dev\DoomDaggerfall\GameMods") / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
DUNGEON = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
GROUP = 7154
SESSION_SECONDS = int(os.environ.get("DDQA_SECONDS", "240"))  # quiet_run's hard limit on one session; overnight runs raise it
# The walk graph of the play folder's Privateer's Hold conversion: the first of these that exists (play folders do not ship it).
POINTS = next((p for p in map(Path, [os.environ.get("DDQA_POINTS", ""), str(PLAY / "data" / "privateershold.points.txt"),
                                     r"D:\dev\DoomDaggerfall-loop\review\encounter-placer\wad\privateershold.points.txt",
                                     r"D:\dev\DoomDaggerfall-loop\review\maploot-dungeon-loot\dungeon1\privateershold.points.txt"]) if str(p) != "." and p.exists()),
              Path("privateershold.points.txt"))
QA = SESSION / "qa"
INBOX, OUTBOX = QA / "inbox.txt", QA / "outbox.jsonl"
DF_INBOX, DF_OUTBOX = QA / "df_inbox.txt", QA / "df_outbox.jsonl"  # Daggerfall's own reader (DoomerfallQaTest.cs)
DF_VERBS = ("window", "choose", "type", "press", "quests", "journal", "inventory", "stats", "riddle")
OPEN = {"travel": "df_fast_travel", "rest": "df_rest", "inventory": "df_inventory", "journal": "df_journal", "character": "df_character",
        "map": "df_map", "spellbook": "df_spellbook", "status": "df_status", "transport": "df_transport", "skills": "df_skills"}
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def say(obj):
    print(json.dumps(obj, separators=(",", ":")))


def lines(path=None):
    path = path or OUTBOX
    if not path.exists():
        return []
    out = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(raw))
        except ValueError:
            out.append({"unparsed": raw})
    return out


CONSOLE_LOGS = ("uz-console.txt", "log-uz-console-txt.txt")  # quiet_run's private desktop writes +logfile under the second name.


def fatal():
    body = "".join((SESSION / "run" / n).read_text(errors="replace") for n in CONSOLE_LOGS if (SESSION / "run" / n).exists())
    return next((k for k in FATAL if k in body), None)


def send(text):
    """Appends one command and returns its id."""
    seq = SESSION / "qa" / "seq"
    n = int(seq.read_text()) + 1 if seq.exists() else 1
    seq.write_text(str(n))
    cid = f"c{n}"
    with open(INBOX, "a", newline="\n") as f:
        f.write(f"{cid} {text}\n")
    return cid


def await_line(match, seconds, path=None):
    end = time.time() + seconds
    while time.time() < end:
        for obj in lines(path):
            if match(obj):
                return obj
        if fatal():
            return {"ok": False, "error": "fatal: " + fatal()}
        time.sleep(0.05)
    return None


def command(words, seconds=10):
    cid = send(" ".join(words))
    got = await_line(lambda o: o.get("id") == cid and "done" not in o, seconds)
    if got is None:
        paused = [o for o in lines() if o.get("event") in ("paused", "resumed")]
        got = {"id": cid, "ok": False, "error": "no reply (game paused or not in a level?)",
               "paused": bool(paused) and paused[-1]["event"] == "paused"}
    return got


def df_command(words, seconds=20):
    """One command to Daggerfall's reader; it answers after the window has had time to change."""
    seq = QA / "df_seq"
    n = int(seq.read_text()) + 1 if seq.exists() else 1
    seq.write_text(str(n))
    cid = f"d{n}"
    with open(DF_INBOX, "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{cid} {' '.join(words)}\n")
    got = await_line(lambda o: o.get("id") == cid, seconds, DF_OUTBOX)
    if got is None:
        got = {"id": cid, "ok": False, "error": "no reply from Daggerfall (not running with -ddqa, or busy loading?)"}
    got.pop("id", None)
    return got


def town_doors():
    """[(n, kind, row)] for the town's building doors, kinds from the converter's building list (cached in the session)."""
    cache = SESSION / "run" / "buildings.json"
    if not cache.exists():
        out = subprocess.run(["dotnet", str(SESSION / "data" / "converter" / "DungeonConverter.dll"), "--group", str(GROUP), "--list-buildings",
                              "--arena2", str(GAME / "DAGGER" / "ARENA2")], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
        cache.write_text(json.dumps({m[0]: m[1] for m in re.findall(r"BUILDING (\d+) (\S+)", out)}))
    kinds = json.loads(cache.read_text())
    rows = [l.split() for l in lumps(SESSION / "data" / "cache" / f"T{GROUP:05d}.ddt")["DDDOORS"].decode().splitlines() if l.strip()]
    doors, seen = [], set()
    for r in rows:
        if r[0] == "0" and r[1] not in seen:  # One door per building.
            seen.add(r[1])
            doors.append((len(doors) + 1, kinds.get(r[1], "?"), r))
    return doors


def go_door(which):
    """Setup: stand 48 units in front of a building's door, facing it (as start does for Privateer's Hold)."""
    doors = town_doors()
    pick = next((d for d in doors if str(d[0]) == which), None) or next((d for d in doors if d[1].lower() == which.lower()), None)
    if not pick:
        return {"ok": False, "error": f"no door {which}"}
    import math
    x, y, z, nx, ny = map(float, pick[2][3:8])
    face = math.degrees(math.atan2(-ny, -nx))
    got = command(["teleport", f"{x + nx * 48:.1f}", f"{y + ny * 48:.1f}", "nan", f"{face:.1f}"])
    return {"ok": got.get("ok", False), "n": pick[0], "kind": pick[1], "setup": True}


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def assemble():
    SESSION.mkdir(parents=True, exist_ok=True)
    # The window commands need a Daggerfall with DoomerfallQaTest.cs. DDQA_DFU_BUILD names such a build (a CliBuild
    # output folder): it goes over a copy of the play folder's portable Daggerfall and gets the same registry isolation
    # as scripts/play/install.py, so it never shares the owner's Daggerfall settings.
    build = os.environ.get("DDQA_DFU_BUILD")
    if build:
        if (SESSION / "dfu").is_junction():
            os.rmdir(SESSION / "dfu")  # Removes the link only.
        if not (SESSION / "dfu").exists():
            shutil.copytree(PLAY / "dfu", SESSION / "dfu")
        shutil.copytree(build, SESSION / "dfu", dirs_exist_ok=True)
        sys.path.insert(0, str(REPO / "scripts" / "play"))
        import install
        install.isolate_registry(SESSION / "dfu")
    for name in ("dfu", "data"):  # Junctions to the play folder: no copy.
        if not (SESSION / name).exists():
            subprocess.check_call(["cmd", "/c", "mklink", "/J", str(SESSION / name), str(PLAY / name)], stdout=subprocess.DEVNULL)
    if (SESSION / "uzdoom").exists():
        shutil.rmtree(SESSION / "uzdoom")
    shutil.copytree(PLAY / "uzdoom", SESSION / "uzdoom")
    for name in ("uzdoom.exe", "uzdoom.pk3"):
        shutil.copy2(BUILD / name, SESSION / "uzdoom" / name)
    for name in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3", "doomerfall-launcher.exe"):
        if (PLAY / name).exists():
            shutil.copy2(PLAY / name, SESSION / name)
    say({"ok": True, "assembled": str(SESSION)})


def start_solo(files):
    """Doom alone on MAP01 of a converted dungeon: no launcher, no Daggerfall (Doom keeps running without it)."""
    run = SESSION / "run"
    # DDQA_VISIBLE=1 is for a person watching a demo (review play.bat): the window opens on their desktop.
    quiet = [] if os.environ.get("DDQA_VISIBLE") == "1" else [sys.executable, QUIET, "--timeout", str(SESSION_SECONDS), "--cwd", str(run), "--"]
    cmd = [*quiet, str(BUILD / "uzdoom.exe"),
           "-iwad", str(GAME / "wads" / "DOOM2.WAD"), "-file", *files, "-ddqa", str(QA), "-config", str(run / "qa.ini"),
           "-noautoload", "-skill", "3", "+logfile", "uz-console.txt", "+vid_fullscreen", "0", "+wipetype", "0",
           "+screenshot_dir", str(QA / "shots"), "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
           "+vid_lowerinbackground", "0", "+map", "MAP01"]
    proc = subprocess.Popen(cmd, cwd=str(run), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    (QA / "pid").write_text(str(proc.pid))
    t0 = time.time()
    if not await_line(lambda o: o.get("event") == "level", 60):
        return say({"ok": False, "error": "no level event in 60 s", "fatal": fatal()})
    say({"ok": True, "solo": True, "seconds": round(time.time() - t0, 1), "pos": command(["pos"])})


def start(dungeon, solo=None):
    run = SESSION / "run"
    (run / "saves").mkdir(parents=True, exist_ok=True)
    QA.mkdir(exist_ok=True)
    if session_pids():  # This session folder's previous run, by its own pids: never by program name.
        quit_session(quiet=True)
        time.sleep(2)
    for old in QA.iterdir():  # Empty the folder rather than remove it: a shell may be sitting in it.
        shutil.rmtree(old) if old.is_dir() else old.unlink()
    INBOX.write_text("")
    for name in ("uz.log", "df.log", "launcher.log") + CONSOLE_LOGS:
        (run / name).unlink(missing_ok=True)
    if solo:
        return start_solo(solo)
    data = SESSION / "data"
    uz = ["-noactivate", "-ddqa", str(QA), "-config", str(run / "qa.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(run / "uz.log"),
          "-nosound", "-noautoload", "-skill", "3", "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "+logfile", "uz-console.txt", "+vid_fullscreen", "0", "+wipetype", "0",
          "+screenshot_dir", str(QA / "shots"), "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+map", f"DDT{GROUP:05d}"]
    df = ["-ddqa", str(QA), "-dfbridgelog", str(run / "df.log"), "-dfsynctest", str(GAME / "DAGGER"), "-dfmute", "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    cmd = [sys.executable, QUIET, "--timeout", str(SESSION_SECONDS), "--", str(SESSION / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
           "--uzdoom", str(SESSION / "uzdoom" / "uzdoom.exe"), "--dfu", str(SESSION / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
           "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    ours = [SESSION / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3") if (SESSION / n).exists()]
    for mod in DRLA + [data / n for n in DUNGEON] + ours:
        cmd += ["--mod", str(mod)]
    for a in uz:
        cmd += ["--uzdoom-arg", a]
    for a in df + DFU_EXTRA:
        cmd += ["--dfu-arg", a]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    (QA / "pid").write_text(str(proc.pid))
    t0 = time.time()
    if not await_line(lambda o: o.get("event") == "level", 60):
        return say({"ok": False, "error": "no level event in 60 s", "fatal": fatal()})
    # Wait for Daggerfall's sync phase 3 (both games in the same place), as the scripted harnesses do.
    while time.time() - t0 < 90:
        p = command(["pos"])
        if p.get("df_phase") == 3:
            break
        time.sleep(0.5)
    else:
        return say({"ok": False, "error": "Daggerfall never reached sync phase 3", "last": p})
    door = next(r for r in (l.split() for l in lumps(SESSION / "data" / "cache" / f"T{GROUP:05d}.ddt")["DDDOORS"].decode().splitlines() if l.strip()) if r[0] == "1")
    x, y, z, nx, ny = map(float, door[3:8])
    import math
    face = math.degrees(math.atan2(-ny, -nx))
    out = {"ok": True, "seconds": round(time.time() - t0, 1), "door": [x, y, z], "teleport": command(["teleport", f"{x + nx * 48:.1f}", f"{y + ny * 48:.1f}", "nan", f"{face:.1f}"])}
    if dungeon:
        command(["con", "dd_tm_use", "1"])
        inside = None
        for _ in range(60):
            time.sleep(0.5)
            p = command(["pos"])
            if p.get("map") and not str(p["map"]).upper().startswith("DDT"):  # Left the town map: a dungeon or building.
                inside = p
                break
        out["inside"] = inside
        out["ok"] = inside is not None
    (QA / "errors_at_start").write_text(json.dumps(new_errors({})[1]))  # Per log: {name: problem lines so far}.
    say(out)


def wait(job, seconds):
    got = await_line(lambda o: o.get("id") == job and o.get("done"), seconds)
    say(got or {"id": job, "done": False, "error": f"still running after {seconds} s"})


def goto(x, y, z, seconds):
    sys.path.insert(0, str(HERE))
    import nav
    graph = nav.Graph(POINTS)
    here = command(["pos"])
    if not here.get("ok"):
        return say(here)
    plan = graph.plan(here["x"], here["y"], here["z"], x, y, z)
    if not plan["ok"] and "no walking route" in plan.get("error", ""):
        # Only a spot that walking cannot reach may use the bot's flight in place of Levitate.
        graph.add_levitation()
        plan = graph.plan(here["x"], here["y"], here["z"], x, y, z)
        if plan["ok"]:
            plan["needs_levitation"] = True
    if not plan["ok"]:
        return say(plan)
    out = {k: v for k, v in plan.items() if k not in ("waypoints", "segments")}
    out["waypoint_count"] = len(plan["waypoints"])
    out["flights"] = []
    end, tics, travelled, i, takeoff = time.time() + seconds, 0, 0.0, -1, None
    for segment in plan["segments"]:
        for (wx, wy, wz) in segment["waypoints"]:
            i += 1
            last = i == len(plan["waypoints"]) - 1
            left = str(max(1, int(end - time.time())))
            if segment["fly"]:
                done = fly(wx, wy, wz, end, out, takeoff)
            takeoff = (wx, wy, wz)
            for attempt in range(0 if segment["fly"] else 2):  # Stuck once: press Use (a closed door on the route), retry.
                # The walk up to a flight ends close beside the ledge.
                job = command(["move_to", str(wx), str(wy), "12" if plan.get("needs_levitation") else ("24" if last else "20"), left])
                done = await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), max(1, end - time.time()) + 2) if job.get("ok") else job
                if attempt or not done or done.get("result") != "stuck":
                    break
                command(["use"])
                out["uses"] = out.get("uses", 0) + 1
                time.sleep(1.0)  # Doors take about a second to open.
            if segment["fly"]:
                out["flights"].append({"from": (done or {}).get("fly_from"), "to": [wx, wy, wz], "result": (done or {}).get("result"),
                                       "landed": [(done or {}).get(k) for k in ("x", "y", "z")]})
            if not done or done.get("result") != "arrived":
                out.update(ok=False, failed_at=i, at=[wx, wy, wz], flying=segment["fly"], last=done)
                return say(out)
            tics += done["tics"]
            travelled += done["travelled"]
    out.update(ok=True, result="arrived", honest=True, tics=tics, seconds_game=round(tics / 35, 1), travelled=round(travelled),
               final=command(["pos"]))
    say(out)


def settle():
    """Waits (up to 1.5 s) until the player stops sliding: Doom keeps about 85 units of momentum after a walk."""
    last = command(["pos"])
    for _ in range(60):
        time.sleep(0.06)
        p = command(["pos"])
        if p.get("tic") == last.get("tic"):  # Two replies in one tic say nothing about movement.
            continue
        if (p.get("x"), p.get("y"), p.get("z")) == (last.get("x"), last.get("y"), last.get("z")):
            break
        last = p
    return last


def walk_to_spot(x, y):
    """Walks to (x, y) and stays: repeats while the slide after arriving carries the player more than 8 units off."""
    for _ in range(4):
        p = settle()
        if ((p["x"] - x) ** 2 + (p["y"] - y) ** 2) ** 0.5 <= 8:
            return p
        job = command(["move_to", f"{x:.1f}", f"{y:.1f}", "4", "5"])
        await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), 8)
    return settle()


def fly(wx, wy, wz, end, out, takeoff=None):
    """One levitation link by flight, from the take-off node (the walk's last waypoint, which the walk graph says is
    clear overhead). The graph is a 24-unit lattice and the body is 32 wide, so rising right beside a ledge can bump its
    underside: when a flight stops below the ledge, take off again 16 and then 32 units further back, on the line from
    the ledge through the take-off node."""
    here = command(["pos"])
    takeoff = takeoff or (here["x"], here["y"], here["z"])
    dx, dy = takeoff[0] - wx, takeoff[1] - wy
    n = max(1e-6, (dx * dx + dy * dy) ** 0.5)
    done = None
    for back in (0, 16, 32):
        p = walk_to_spot(takeoff[0] + dx / n * back, takeoff[1] + dy / n * back)
        if abs(p["z"] - takeoff[2]) > 24:  # Never fly from anywhere but the planned floor: it could reach unchecked places.
            return {"done": True, "result": "wrong_floor", "flew": False, "takeoff": list(takeoff), "x": p["x"], "y": p["y"], "z": p["z"]}
        if back:
            out["flight_retries"] = out.get("flight_retries", 0) + 1
        job = command(["fly_to", str(wx), str(wy), str(wz), "12", str(max(1, int(end - time.time())))])
        done = await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), max(1, end - time.time()) + 2) if job.get("ok") else job
        if not done or done.get("result") != "stuck" or done.get("z", 0) >= wz:
            break
    return done


PROBLEM = re.compile(r"VM execution aborted|Execution could not continue|DIED WITH FATAL|Script error|Tried to read from address zero|"
                     r"Unknown (class|actor|state)|has no frames|Attempt to|out of bounds|access violation|exception", re.I)


def problem_lines():
    """{log name: its problem lines}, each log counted on its own so a line from one never shifts another's count."""
    out = {}
    for name in CONSOLE_LOGS + ("uz.log",):
        log = SESSION / "run" / name
        if log.exists():
            out[name] = [f"{name}: {l.strip()[:200]}" for l in log.read_text(errors="replace").splitlines() if PROBLEM.search(l)]
    return out


def start_marks():
    """How many problem lines each log had when start reached the level ({} before any start)."""
    base = QA / "errors_at_start"
    try:
        marks = json.loads(base.read_text()) if base.exists() else {}
    except ValueError:
        marks = {}
    return marks if isinstance(marks, dict) else {}


def new_errors(since=None):
    """Problem lines added to each log after since ({log: count}; default: when start reached the level).
    Returns (lines, marks): pass marks back as since next time to get only what came after this call."""
    since = start_marks() if since is None else since
    got = problem_lines()
    return [l for name, ls in got.items() for l in ls[since.get(name, 0):]], {name: len(ls) for name, ls in got.items()}


def errors(everything=False):
    """Problem lines in Doom's logs (crashes, VM aborts, script errors) that came after start reached the level: the mods'
    load-time warnings (DRLA's DRPG... classes) are the same every launch and are left out unless everything is set."""
    return new_errors({} if everything else None)[0]


def targets(n=5, radius=3000):
    """The nearest living hostiles (monsters, Daggerfall's monsters) as short rows: ref class hp dist sight."""
    got = command(["actors", str(radius), "60"])
    rows = [a for a in got.get("actors", []) if a["kind"] in ("monster", "mook")]
    rows.sort(key=lambda a: (-a["los"], a["dist"]))
    return [{"ref": a["ref"], "class": a["class"], "hp": a["health"], "dist": a["dist"], "sight": a["los"]} for a in rows[:n]]


def fight(ref, seconds=10.0, mode=""):
    """attack, then wait for its end: one blocking call that returns the result line."""
    job = command(["attack", ref, str(seconds)] + ([mode] if mode else []))
    if not job.get("ok"):
        return job
    done = await_line(lambda o: o.get("id") == job["id"] and o.get("done"), seconds + 5)
    return {k: v for k, v in (done or {"result": "no reply"}).items() if k not in ("id", "done", "tic")}


def hunt(seconds=60.0, per=10.0):
    """Fights the nearest hostile in sight, then the next, until none is in sight or the time ends."""
    end, fights = time.time() + seconds, []
    while time.time() < end:
        seen = [t for t in targets(5) if t["sight"]]
        if not seen:
            break
        r = fight(seen[0]["ref"], min(per, max(1, end - time.time())))
        fights.append({"class": seen[0]["class"], **{k: r.get(k) for k in ("result", "gun", "dmg", "hits", "kills", "ammo_used")}})
        if r.get("result") in ("died", "gun_changed") or str(r.get("error", "")).startswith("fatal"):
            break
    return {"ok": True, "fights": len(fights), "kills": sum(1 for f in fights if f["result"] == "killed"), "log": fights,
            "left_in_sight": len([t for t in targets(5) if t["sight"]])}


def summary():
    """Setup commands used and every flight, from the session's own logs (inbox and outbox)."""
    setup = [l.split(" ", 1)[1] for l in INBOX.read_text().splitlines() if len(l.split()) > 1 and l.split()[1] in ("teleport", "god", "kill", "con")
             and not l.split(" ", 1)[1].startswith("con netevent df_")]  # `open`: the player's own key binding, not setup
    setup += [l.split(" ", 1)[1] for l in DF_INBOX.read_text().splitlines() if len(l.split()) > 1 and l.split()[1] == "riddle"] if DF_INBOX.exists() else [] \
        if INBOX.exists() else []
    flights = [{k: o.get(k) for k in ("tic", "result", "from", "to")} for o in lines() if o.get("event") == "flew"]
    text = ["QA run summary", f"setup commands: {len(setup)}"] + [f"  {s}" for s in setup]
    text.append(f"flights (QA bot flight in place of Levitate): {len(flights)}")
    text += [f"  tic {f['tic']}: {f['result']}, from {f['from']} to {f['to']}" for f in flights]
    (QA / "summary.txt").write_text("\n".join(text) + "\n")
    say({"ok": True, "setup": setup, "flights": flights, "file": str(QA / "summary.txt")})


def session_pids():
    """This session's processes, by pid only: the one qa.py started, and the games this session's launcher log names."""
    pids = []
    if (QA / "pid").exists():
        # The quiet_run qa.py started, only while that pid's command line is still quiet_run with this session's launcher.
        pid = (QA / "pid").read_text().strip()
        line = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine"],
                              capture_output=True, text=True).stdout if pid.isdigit() else ""
        if "quiet_run.py" in line and str(SESSION).lower() in line.lower():
            pids.append(pid)
    log = SESSION / "run" / "launcher.log"
    if log.exists():
        for pid in re.findall(r"started (?:UZDoom|Daggerfall Unity) pid (\d+)", log.read_text(errors="replace")):
            # Only while that pid is still a program inside this session folder: a reused pid could be the owner's game.
            path = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).Path"],
                                  capture_output=True, text=True).stdout.strip()
            if path and Path(path).resolve().is_relative_to(SESSION.resolve()):
                pids.append(pid)
    return [p for p in pids if p]


def quit_session(quiet=False):
    pids = session_pids()
    for pid in pids:  # quiet_run's timeout has been seen to leave the games running, so end them by their own pids too.
        subprocess.call(["taskkill", "/F", "/T", "/PID", pid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (QA / "pid").unlink(missing_ok=True)  # A stale pid must never be killed later: Windows reuses them.
    if not quiet:
        say({"ok": True, "quit": pids})


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    verb = args[0]
    if verb == "assemble":
        assemble()
    elif verb == "start":
        global SESSION_SECONDS
        if "--seconds" in args:  # quiet_run's hard limit on this session (default DDQA_SECONDS or 240).
            SESSION_SECONDS = int(args[args.index("--seconds") + 1])
        start("--dungeon" in args, args[args.index("--solo") + 1:] if "--solo" in args else None)
    elif verb == "wait":
        wait(args[1], float(args[2]) if len(args) > 2 else 30)
    elif verb == "goto":
        goto(float(args[1]), float(args[2]), float(args[3]), float(args[4]) if len(args) > 4 else 60)
    elif verb == "targets":
        say(targets(int(args[1]) if len(args) > 1 else 5))
    elif verb == "fight":
        say(fight(args[1], float(args[2]) if len(args) > 2 else 10, args[3] if len(args) > 3 else ""))
    elif verb == "hunt":
        say(hunt(float(args[1]) if len(args) > 1 else 60))
    elif verb == "errors":
        say({"ok": True, "errors": errors(), "fatal": fatal()})
    elif verb == "events":
        say([o for o in lines() + lines(DF_OUTBOX) if "event" in o])
    elif verb == "summary":
        summary()
    elif verb in DF_VERBS:
        say(df_command(args))
    elif verb == "open" and len(args) > 1 and args[1] in OPEN:
        say(command(["con", "netevent", OPEN[args[1]]]))
    elif verb == "doors":
        say([f"{n} {k} {float(r[3]):.0f} {float(r[4]):.0f}" for n, k, r in town_doors() if len(args) < 2 or k.lower() == args[1].lower()])
    elif verb == "door":
        say(go_door(args[1]))
    elif verb == "quit":
        quit_session()
    else:
        say(command(args))


if __name__ == "__main__":
    main()
