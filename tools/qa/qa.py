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
  qa.py start --load <save.zds>  Start paired from a Doom save (Daggerfall follows with -dfflow), where the save is: no
                                 teleport. Extra Daggerfall test flags go in DDQA_DFU_ARGS.
  qa.py doors                    (engine) The town map's building doors (kind 0, target = building) and dungeon entrances.
  qa.py start --dungeon --levitate  Also has Daggerfall ready its own Levitate spell (test flag -dfqalevitate), so goto's
                                 flights cast it with Doom's cast key and fly on it ("fly_to ... lev"), not the bot's flight.
  qa.py reach <target> [seconds] One command to a thing, by the walk graph in dungeons and by straight walks that go round
                                 what blocks them in towns and buildings; closed doors on the way are opened with Use.
                                 target: exit (the dungeon's or building's exit: walk, face, Use, and wait for the next
                                 map) | door | door:<building id> (a town building's door from the town cache, then in) |
                                 an actors ref | a 16-digit Daggerfall id | a kind (npc, item, monster, mook, guard) |
                                 part of a class name | kind:part (npc:Smith) | kind@x,y,z (the nearest of that kind
                                 to the spot, within 24 units; replays use it). Ends facing the thing.
  qa.py exits | face x y         (engine) The current building's or dungeon's exits; turn toward a spot.
  qa.py autokill [on|off]        Setup: any hostile the player is about to bump into dies through the normal damage
                                 (player as source), so quests see the kill. Each one is an autokill event.
  Every stuck walk, Levitate cast, flight and autokill goes into the summary (qa/trouble.jsonl and the events).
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
  qa.py quest [name part]        Running quests: tasks set, people (where placed, hidden), foes with Doom ids for
                                 `reach <id>`, quest items (carried or not).
  qa.py power                    Setup: every attribute and skill 100, 50 lockpicks, 100,000 gold, full health
                                 (the main quest dungeon saves, tools/mainquest/dungeon_saves.py).
  qa.py riddle [index]           Setup: Daggerfall's riddle box for action text 5400+index (default 6, answer "one").
  qa.py doors [kind]             Town building doors here (Gothway Garden): n, kind (Temple, GuildHall, Tavern...).
  qa.py door <n|kind>            Setup: teleport to the front of that building door, facing it. Then `use` enters.
  qa.py events                   Print the events written since the session started.
  qa.py quit                     End the session.

Every command and reply is kept in the session's inbox.txt and outbox.jsonl, so a run can be replayed.
"""
import json
import math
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
DF_VERBS = ("window", "choose", "type", "press", "quests", "journal", "inventory", "stats", "riddle", "power", "quest")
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
    if got is None and DF_INBOX.exists():
        # A Daggerfall box that only closes (a perk or level-up notice mid-walk) pauses Doom: close it as a player would
        # and wait for the same command again (it is still queued, so it is not sent twice).
        w = df_command(["window"], 5)
        if w.get("window") == "DaggerfallMessageBox" and w.get("choices") == ["close"]:
            df_command(["choose", "close"], 5)
            note("closed_box", text=str(w.get("text", ""))[:80])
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


def start(dungeon, solo=None, levitate_setup=False):
    run = SESSION / "run"
    (run / "saves").mkdir(parents=True, exist_ok=True)
    QA.mkdir(exist_ok=True)
    if session_pids():  # This session folder's previous run, by its own pids: never by program name.
        quit_session(quiet=True)
        time.sleep(2)
    for old in QA.iterdir():  # Empty the folder rather than remove it: a shell may be sitting in it.
        shutil.rmtree(old) if old.is_dir() else old.unlink()
    INBOX.write_text("")
    if levitate_setup:  # Daggerfall readies its own Levitate spell for the cast key (DoomerfallQaLevitateTest).
        (QA / "levitate").write_text("1")
    for name in ("uz.log", "df.log", "launcher.log") + CONSOLE_LOGS:
        (run / name).unlink(missing_ok=True)
    if solo:
        return start_solo(solo)
    data = SESSION / "data"
    load = os.environ.get("DDQA_LOAD", "")  # set by start --load: a Doom save, loaded paired with Daggerfall's -dfflow
    if load:
        shutil.copy2(load, run / "saves" / "qa-load.zds")
    uz = ["-noactivate", "-ddqa", str(QA), "-config", str(run / "qa.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(run / "uz.log"),
          "-nosound", "-noautoload", "-skill", "3", "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "+logfile", "uz-console.txt", "+vid_fullscreen", "0", "+wipetype", "0",
          "+screenshot_dir", str(QA / "shots"), "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          ] + (["-dfflow", "-loadgame", "qa-load.zds"] if load else ["+map", f"DDT{GROUP:05d}"])
    df = ["-ddqa", str(QA), "-dfbridgelog", str(run / "df.log"), "-dfflow" if load else "-dfsynctest", str(GAME / "DAGGER"), "-dfmute", "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    cmd = [sys.executable, QUIET, "--timeout", str(SESSION_SECONDS), "--", str(SESSION / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
           "--uzdoom", str(SESSION / "uzdoom" / "uzdoom.exe"), "--dfu", str(SESSION / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
           "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    ours = [SESSION / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3") if (SESSION / n).exists()]
    for mod in DRLA + [data / n for n in DUNGEON] + ours:
        cmd += ["--mod", str(mod)]
    for a in uz:
        cmd += ["--uzdoom-arg", a]
    for a in df + DFU_EXTRA + (["-dfqalevitate", str(run / "levitate.log")] if levitate_setup else []):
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
    if load:  # Where the save put the player: no teleport.
        (QA / "errors_at_start").write_text(json.dumps(new_errors({})[1]))
        (QA / "start_seq").write_text((QA / "seq").read_text())
        return say({"ok": True, "seconds": round(time.time() - t0, 1), "loaded": load, "pos": command(["pos"])})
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
    (QA / "start_seq").write_text((QA / "seq").read_text())
    say(out)


def wait(job, seconds):
    got = await_line(lambda o: o.get("id") == job and o.get("done"), seconds)
    say(got or {"id": job, "done": False, "error": f"still running after {seconds} s"})


def note(kind, **fields):
    """One line in the session's qa/trouble.jsonl: every stuck walk, flight, Levitate cast, teleport and autokill the run
    summary lists."""
    with open(QA / "trouble.jsonl", "a", newline="\n") as f:
        f.write(json.dumps({"kind": kind, **fields}, separators=(",", ":")) + "\n")


def graph_for(here):
    """The walk graph for the map the player is in, when the player stands on it (dungeons only: towns and building
    interiors have none), else None."""
    sys.path.insert(0, str(HERE))
    import nav
    points = runtime_points(str(here.get("map", "")).upper()) or POINTS
    if str(here.get("map", "")).upper().startswith("DDT") or not points.exists():
        return None
    graph = nav.Graph(points)
    return graph if graph.near(here["x"], here["y"], here["z"], reach=48) is not None else None


def runtime_points(name):
    """The walk graph of a dungeon the game converted while playing (a quest's or travel's dungeon, map DDSxxxxx): the
    same converter run again on the same group writes the same map with its points file (about 12 s, once per session;
    kept in qa/graphs). None for any other map."""
    if not re.fullmatch(r"DDS[0-9A-Z]{5}", name):
        return None
    group = 1000000 + int(name[3:], 36)  # SiteExport.cs SpaceMapName: SpaceBase + base 36
    if group < 30000000:  # RuntimeDungeon.cs DungeonGroupBase: below it are building interiors
        return None
    keep = QA / "graphs" / f"{group}.points.txt"
    if not keep.exists():
        work = QA / "graphs" / f"work{group}"
        shutil.rmtree(work, ignore_errors=True)
        subprocess.run([str(SESSION / "data" / "converter" / "DungeonConverter.exe"), "--group", str(group), "--ddt", str(work / "map.ddt"),
                        "--out", str(work), "--arena2", str(GAME / "DAGGER" / "ARENA2")], capture_output=True, timeout=300)
        found = list(work.glob("*.points.txt"))
        if not found:
            return None
        found[0].replace(keep)
        shutil.rmtree(work, ignore_errors=True)
    return keep


def goto(x, y, z, seconds, quiet=False):
    sys.path.insert(0, str(HERE))
    import nav
    here = command(["pos"])
    if not here.get("ok"):
        return here if quiet else say(here)
    graph = graph_for(here)
    if graph is None:  # No walk graph here: walk straight, going round what blocks the way.
        out = walk(x, y, 24, seconds)
        return out if quiet else say(out)
    # Door nodes this session could not get through (a locked door): every plan goes round them. Node ids belong to one
    # map's graph, so each map keeps its own list (a shared list blocked Wayrest's start with Privateer's Hold's ids).
    saved = QA / f"blocked-{here.get('map', 'map')}.json"
    graph.blocked = set(json.loads(saved.read_text())) if saved.exists() else set()
    end, replans = time.time() + seconds, 0
    while True:
        out = run_plan(graph, here, x, y, z, end)
        failed = out.get("last") or {}
        if out.get("ok") or out.get("flying") or failed.get("result") != "stuck" or replans >= 4 or time.time() >= end:
            break
        # Stuck for good: block the door nodes near where the walk stopped and the waypoint it wanted, and plan again.
        near = [n for n, (nx, ny, nf, _c, door) in graph.nodes.items() if door and abs(nf - failed.get("z", 0)) < 32 and
                min(math.hypot(nx - failed.get("x", 0), ny - failed.get("y", 0)), math.hypot(nx - out["at"][0], ny - out["at"][1])) < 64]
        kind = "blocked_door"
        if not near:  # Not a door: something the walk graph does not know of. Go round the waypoint it could not reach.
            kind = "blocked_spot"
            near = [n for n, (nx, ny, nf, _c, _d) in graph.nodes.items() if abs(nf - out["at"][2]) < 32 and
                    math.hypot(nx - out["at"][0], ny - out["at"][1]) < 40]
        if not near or set(near) <= graph.blocked:
            break
        graph.blocked |= set(near)
        saved.write_text(json.dumps(sorted(graph.blocked)))
        note(kind, at=out["at"], nodes=len(near))
        replans += 1
        here = command(["pos"])
    out["replans"] = replans
    return out if quiet else say(out)


def run_plan(graph, here, x, y, z, end):
    """Plans from here to (x, y, z) and walks (and flies) the plan. Returns the outcome."""
    plan = graph.plan(here["x"], here["y"], here["z"], x, y, z)
    if not plan["ok"] and "no walking route" in plan.get("error", ""):
        # Only a spot that walking cannot reach may use the bot's flight in place of Levitate.
        graph.add_levitation()
        plan = graph.plan(here["x"], here["y"], here["z"], x, y, z)
        if plan["ok"]:
            plan["needs_levitation"] = True
    if not plan["ok"]:
        return plan
    out = {k: v for k, v in plan.items() if k not in ("waypoints", "segments")}
    out["waypoint_count"] = len(plan["waypoints"])
    out["flights"] = []
    tics, travelled, i, takeoff = 0, 0.0, -1, None
    prev = (here["x"], here["y"], here["z"])
    for segment in plan["segments"]:
        for (wx, wy, wz) in segment["waypoints"]:
            i += 1
            last = i == len(plan["waypoints"]) - 1
            if segment["fly"]:
                done = fly(wx, wy, wz, end, out, takeoff)
                out["flights"].append({"from": (done or {}).get("fly_from"), "to": [wx, wy, wz], "result": (done or {}).get("result"),
                                       "levitate": bool((done or {}).get("lev")), "landed": [(done or {}).get(k) for k in ("x", "y", "z")]})
            elif wz < prev[2] - DROP:
                done = drop(prev, (wx, wy, wz), end, out)
            else:
                # The walk up to a flight ends close beside the ledge.
                done = step(wx, wy, 12 if plan.get("needs_levitation") else (24 if last else 20), end, out)
            takeoff = prev = (wx, wy, wz)
            if not done or done.get("result") != "arrived":
                out.update(ok=False, failed_at=i, at=[wx, wy, wz], flying=segment["fly"], last=done)
                return out
            tics += done.get("tics", 0)
            travelled += done.get("travelled", 0)
    out.update(ok=True, result="arrived", honest=True, tics=tics, seconds_game=round(tics / 35, 1), travelled=round(travelled),
               final=command(["pos"]))
    return out


DROP = 24  # Doom's step height: a waypoint lower than the last by more than this is a drop off a ledge.
DROP_PUSH = (0, 4, 8, 12, 16, 24, 32, 40, 48)  # how far past a drop's node the bot walks on, at most, until it falls
DROP_SIDE = (12, -12, 20, -20)  # then how far to either side of the way (tools/dungeon_converter/DropCensus.cs)


def drop(frm, to, end, out):
    """Walks off a ledge to the node below it. Arriving near the node is not enough: Doom's square body stays on the
    ledge while any part of it is over the ledge, and a drop's lower node can lie within a body width of the edge
    (Wayrest's pit at (-637, 1859), 13 units in; Woodborne Hall's shaft at (1332, 1200), on the edge). With the plain
    walk's 20-unit arrival the bot stopped on the ledge and walked the low floor's waypoints along the upper floor
    (work/notes/20261214-104327.md). So: walk onto the node exactly, then on in the same direction a few units at a
    time until the body has fallen, up to 48 units past it. Still up after that (a ramp or stairs going on down past
    the node: tools/dungeon_converter/drop_census.py counts such links): noted as drop_held, and the walk goes on from
    there as before."""
    (fx, fy, fz), (wx, wy, wz) = frm, to
    # A plain move first: the body can fall before it reaches the node and then meet the wall under the ledge, which
    # is not a stuck walk. Only a walk that stays up there gets the stuck recovery.
    done = move(wx, wy, 4, min(10, max(1, end - time.time())))
    if not done or done.get("result") not in ("arrived", "stuck"):
        return done
    if done.get("result") == "stuck" and settle().get("z", fz) > wz + DROP:
        done = step(wx, wy, 4, end, out)
        if not done or done.get("result") != "arrived":
            return done
    done = {**done, "result": "arrived"}
    dx, dy = wx - fx, wy - fy
    n = math.hypot(dx, dy) or 1.0
    here = done
    # On past the node, then (a ledge running on beside the way: Daggerfall's (-1092, 108)) a little to either side.
    tries = [(extra, 0) for extra in DROP_PUSH] + [(along, side) for side in DROP_SIDE for along in (0, 12, 24)]
    for extra, side in tries:
        if extra or side:
            move(wx + (dx * extra - dy * side) / n, wy + (dy * extra + dx * side) / n, 3, min(2, max(1, end - time.time())))
        here = settle()
        if here.get("z", fz) <= wz + DROP:
            if extra:
                note("drop_walked_on", at=[wx, wy, wz], extra=extra)
            return {**done, **{k: here[k] for k in ("x", "y", "z") if k in here}}
    note("drop_held", at=[here.get("x"), here.get("y"), here.get("z")], goal=[wx, wy, wz])
    out["drop_held"] = out.get("drop_held", 0) + 1
    return {**done, **{k: here[k] for k in ("x", "y", "z") if k in here}}


def settle(seconds=2.0):
    """The player's position once a fall (if any) has ended: two readings 0.2 s apart at the same height."""
    last = command(["pos"])
    stop = time.time() + seconds
    while time.time() < stop:
        time.sleep(0.2)
        now = command(["pos"])
        if abs(now.get("z", 0) - last.get("z", 0)) < 0.5:
            return now
        last = now
    return last


def move(x, y, tolerance, seconds):
    """One move_to job, waited for. Returns its done line (or the refusal)."""
    job = command(["move_to", f"{x:.1f}", f"{y:.1f}", str(tolerance), str(max(1, int(seconds)))])
    if not job.get("ok"):
        return job
    return await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), max(1, seconds) + 3) or {"result": "no reply"}


def step(x, y, tolerance, end, out):
    """Walks to one spot. When stuck: press Use (a closed door), then go round the obstacle: a short walk 64 units to
    each side of the line to the spot, then try again. Every stuck walk is noted for the run summary."""
    done = None
    for attempt in range(6):
        done = move(x, y, tolerance, end - time.time())
        if not done or done.get("result") != "stuck" or time.time() >= end:
            return done
        at = [done.get("x"), done.get("y"), done.get("z")]
        note("stuck", at=at, goal=[round(x), round(y)], attempt=attempt)
        out["stuck"] = out.get("stuck", 0) + 1
        if attempt == 0:
            open_door(done, x, y)
            out["uses"] = out.get("uses", 0) + 1
            continue
        dx, dy = x - done["x"], y - done["y"]
        n = max(1e-6, math.hypot(dx, dy))
        if attempt in (1, 2):
            # Line up: the walk graph's points can sit a few units off the middle of a gap barely wider than the
            # player (a 37.5-unit gap in Privateer's Hold, 11 units off). Walk the same line shifted a little sideways.
            # The second time crouched, with the crouch control held: a gap too low for a standing player (Doom's square
            # body stands on the highest floor under it, so on a ramp down into a low doorway it rides too high:
            # Privateer's Hold at (768, 480)).
            crouch = attempt == 2
            if crouch:
                command(["con", "+crouch"])
                time.sleep(0.5)
            px, py = -dy / n, dx / n
            passed = None
            for k in (0, 6, -6, 11, -11, 16, -16):
                if k:
                    move(done["x"] + px * k, done["y"] + py * k, 3, min(2, end - time.time()))
                shifted = move(x + px * k, y + py * k, tolerance, min(4, end - time.time()))
                if shifted and shifted.get("result") == "arrived":
                    passed = shifted
                    note("crouched" if crouch else "lined_up", at=at, goal=[round(x), round(y)], shift=k)
                    break
            if crouch:
                command(["con", "-crouch"])
            if passed:
                return passed
            continue
        # Go round: sidestep left, right, then further back-left and back-right of the line to the goal.
        side = [(-dy / n, dx / n), (dy / n, -dx / n)][attempt % 2]
        back = 0 if attempt < 4 else -48
        move(done["x"] + side[0] * 64 + dx / n * back, done["y"] + side[1] * 64 + dy / n * back, 16, min(3, end - time.time()))
    return done


def door_leaf(px, py, pz):
    """The converted-dungeon door leaf nearest the player, as its two ends, from the leaf's collision links (engine
    `actors ... doorlink`), or None. Links next to each other stand 2.25 units apart, so a chain of them is one leaf."""
    got = [a for a in command(["actors", "120", "300", "doorlink"]).get("actors", []) if abs(a["z"] - pz) < 64]
    if not got:
        return None
    leaf, rest, grew = [got[0]], got[1:], True
    while grew:
        grew = False
        for a in list(rest):
            if any(math.hypot(a["x"] - b["x"], a["y"] - b["y"]) <= 4.5 for b in leaf):
                leaf.append(a)
                rest.remove(a)
                grew = True
    a, b = max(((p, q) for p in leaf for q in leaf), key=lambda pq: math.hypot(pq[0]["x"] - pq[1]["x"], pq[0]["y"] - pq[1]["y"]))
    return (a["x"], a["y"]), (b["x"], b["y"])


def crosses(p, q, a, b):
    """True when segment p-q crosses segment a-b."""
    def side(o, s, t):
        return (s[0] - o[0]) * (t[1] - o[1]) - (s[1] - o[1]) * (t[0] - o[0])
    return side(p, q, a) * side(p, q, b) < 0 and side(a, b, p) * side(a, b, q) < 0


def open_door(here, x, y):
    """Stuck on the way to (x, y): if a door leaf lies across the way, open it as a player would. A Daggerfall door swings
    on a hinge at one end and waits, without pushing, while a body stands where it swings (door_objects.zs DFDoor.Tick),
    so the bot first steps back out of reach of the leaf from either end, then faces the leaf, presses Use and gives the
    door its 1.5 s to open. Anything else: one plain Use (a Doom door or switch)."""
    me = (here["x"], here["y"])
    leaf = door_leaf(here["x"], here["y"], here.get("z", 0))
    if not leaf or not crosses(me, (x, y), *leaf):
        command(["use"])
        time.sleep(1.0)
        return
    (ax, ay), (bx, by) = leaf
    length = max(1.0, math.hypot(bx - ax, by - ay))
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    nx, ny = -(by - ay) / length, (bx - ax) / length
    if (me[0] - cx) * nx + (me[1] - cy) * ny < 0:
        nx, ny = -nx, -ny
    # Out of the circle the leaf sweeps round either end (the hinge is one of them): the leaf's full length past the end
    # links (3), plus the corner of Doom's square body (16 x 1.42) and 2 to spare, but within Use's 64-unit reach.
    d = min(60.0, math.sqrt(max(0.0, (length + 3 + 22.7 + 2) ** 2 - (length / 2) ** 2)))
    move(cx + nx * d, cy + ny * d, 6, 4)
    job = command(["face", f"{cx:.1f}", f"{cy:.1f}"])
    await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), 4)
    command(["use"])
    note("door", leaf=[round(cx), round(cy)], stood=round(d))
    time.sleep(2.0)


def walk(x, y, tolerance, seconds):
    """Straight walk with stuck recovery, for maps with no walk graph (towns, building interiors)."""
    out = {"graph": False}
    done = step(x, y, tolerance, time.time() + seconds, out)
    out.update(ok=bool(done) and done.get("result") == "arrived", result=(done or {}).get("result"), last=done)
    return out


def find_actor(target):
    """The nearest actor matching target: an actors ref, a 16-digit Daggerfall record id, a kind (npc, item, monster,
    mook, guard), a piece of a class name, or kind:piece (npc:Smith)."""
    got = command(["actors", "100000", "4000"]).get("actors", [])  # Big dungeons hold over 1500 (Wayrest: 1535).
    if "@" in target:  # kind@x,y,z: the nearest actor of that kind to a spot, within 24 units (replays: refs change every run).
        kind, spot = target.split("@", 1)
        x, y, z = map(float, spot.split(","))
        near = [(math.dist((a["x"], a["y"], a["z"]), (x, y, z)), a) for a in got if not kind or a["kind"] == kind]
        best = min(near, key=lambda d: d[0], default=(None, None))
        return best[1] if best[0] is not None and best[0] <= 24 else None  # Loot piles can be 48 apart (mq10).
    kind, _, piece = target.partition(":") if ":" in target else ("", "", target)
    for a in got:  # Sorted nearest first.
        if target.lower() in (a["ref"].lower(), a["df"].lower()):
            return a
    for a in got:
        if kind and a["kind"] != kind:
            continue
        if (not kind and a["kind"] == piece.lower()) or piece.lower() in a["class"].lower():
            return a
    return None


def use_door(x, y, z, nx, ny, seconds):
    """Walks to the front of a door (40 units out along its normal), faces it, presses Use and waits for the map to
    change. Returns the outcome."""
    before = command(["pos"])
    walked = goto(x + nx * 40, y + ny * 40, z, seconds, quiet=True)
    if not walked.get("ok"):
        return {"ok": False, "error": "could not walk to the door", "door": [x, y, z], "walk": walked}
    for _ in range(3):
        job = command(["face", f"{x:.1f}", f"{y:.1f}"])
        await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), 4)
        command(["use"])
        for _ in range(60):
            time.sleep(0.25)
            p = command(["pos"])
            if p.get("ok") and p.get("map") != before.get("map"):
                time.sleep(1.0)
                # A building can greet the player with a Daggerfall box that holds Doom paused until dismissed (a
                # player presses a key): close it with the test console command, and wait out the building's conversion.
                after = command(["pos"])
                for i in range(40):
                    if after.get("ok"):
                        break
                    if i % 4 == 0:
                        command(["con", "dd_qa_closeui"])
                        note("closed_box", map=p["map"])
                    time.sleep(1.0)
                    after = command(["pos"])
                return {"ok": True, "result": "through", "from_map": before.get("map"), "map": p["map"], "pos": after, "walk": walked}
        walked = goto(x + nx * 28, y + ny * 28, z, 5, quiet=True)  # Closer, and try again.
    return {"ok": False, "error": "Use at the door did not change the map", "door": [x, y, z], "pos": command(["pos"])}


def reach(target, seconds=120):
    """One command to a quest person, item, enemy, exit or town door. See the module docstring."""
    t0 = time.time()
    here = command(["pos"])
    if not here.get("ok"):
        return here
    if target == "exit":
        exits = command(["exits"]).get("exits", [])
        if not exits:
            return {"ok": False, "error": "no exit here (only buildings and dungeons have exits; in a town use: reach door)"}
        e = min(exits, key=lambda e: e["dist"])
        out = use_door(e["x"], e["y"], e["z"], e["nx"], e["ny"], seconds)
    elif target == "door" or target.startswith("door:"):
        if not str(here.get("map", "")).upper().startswith("DDT"):
            return {"ok": False, "error": "town doors are only on a town map"}
        # The live map's doors (engine `doors`, nearest first): the cache's own list is in the town's coordinates, which
        # are not this map's once the treadmill has moved its origin.
        rows = [d for d in command(["doors"]).get("doors", []) if d["kind"] == 0 and (target == "door" or str(d["target"]) == target[5:])]
        if not rows:
            return {"ok": False, "error": "no such building door on this map (see: qa.py doors)"}
        d = rows[0]
        out = use_door(d["x"], d["y"], d["z"], d["nx"], d["ny"], seconds)
        out["building"] = d["target"]
    else:
        a = find_actor(target)
        if not a:
            return {"ok": False, "error": f"nothing called {target} here"}
        near = {"item": 16, "npc": 56, "guard": 56}.get(a["kind"], 64)
        out = goto(a["x"], a["y"], a["z"], seconds, quiet=True)
        p = command(["pos"])
        dist = math.hypot(a["x"] - p["x"], a["y"] - p["y"]) if p.get("ok") else None
        if dist is not None and dist > near:  # The graph's node can be a little off: the last stretch straight.
            walk(a["x"], a["y"], near, 8)
            p = command(["pos"])
            dist = math.hypot(a["x"] - p["x"], a["y"] - p["y"])
        job = command(["face", str(a["x"]), str(a["y"])])
        await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), 4)
        out = {"ok": dist is not None and dist <= near + 24, "target": {k: a[k] for k in ("ref", "kind", "class", "df", "x", "y", "z")},
               "dist": round(dist or 0), "walk": {k: out.get(k) for k in ("ok", "result", "graph", "stuck", "uses", "flights", "failed_at", "error") if k in out}}
    out["seconds"] = round(time.time() - t0, 1)
    return out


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


def levitate():
    """Casts Daggerfall's Levitate with Doom's cast key (the same netevent the key sends) when the session was started
    with --levitate (Daggerfall then has the spell ready as its last spell). True once the player is flying by it."""
    if not (QA / "levitate").exists():
        return False
    if command(["pos"]).get("flying"):
        return True
    command(["con", "netevent", "df_cast"])
    for _ in range(40):
        time.sleep(0.1)
        if command(["pos"]).get("flying"):
            note("cast", spell="Levitate", ok=True)
            return True
    note("cast", spell="Levitate", ok=False)
    return False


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
        lev = levitate()
        job = command(["fly_to", str(wx), str(wy), str(wz), "12", str(max(1, int(end - time.time())))] + (["lev"] if lev else []))
        done = await_line(lambda o: o.get("id") == job.get("id") and o.get("done"), max(1, end - time.time()) + 2) if job.get("ok") else job
        if done is not None:
            done["lev"] = lev
        note("levitated" if lev else "flew", to=[wx, wy, wz], result=(done or {}).get("result"))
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
    setup = [l.split(" ", 1)[1] for l in INBOX.read_text().splitlines() if len(l.split()) > 1 and l.split()[1] in ("teleport", "god", "kill", "con", "autokill")
             and "df_cast" not in l and "crouch" not in l
             and not l.split(" ", 1)[1].startswith("con netevent df_")] if INBOX.exists() else []  # `open`: the player's own key binding, not setup
    setup += [l.split(" ", 1)[1] for l in DF_INBOX.read_text().splitlines() if len(l.split()) > 1 and l.split()[1] in ("riddle", "power")] if DF_INBOX.exists() else []
    events = lines()
    flights = [{k: o.get(k) for k in ("tic", "result", "from", "to")} for o in events if o.get("event") == "flew"]
    levitated = [{k: o.get(k) for k in ("tic", "result", "from", "to")} for o in events if o.get("event") == "levitated"]
    kills = [{k: o.get(k) for k in ("tic", "class", "df", "at")} for o in events if o.get("event") == "autokill"]
    trouble = [json.loads(l) for l in (QA / "trouble.jsonl").read_text().splitlines() if l.strip()] if (QA / "trouble.jsonl").exists() else []
    stuck = [t for t in trouble if t["kind"] == "stuck"]
    casts = [t for t in trouble if t["kind"] == "cast"]
    # start places the player at Privateer's Hold's door with one teleport: listed, but apart from the run's own.
    first = int((QA / "start_seq").read_text()) if (QA / "start_seq").exists() else 0
    teleports = [l.split(" ", 1)[1] + ("  (start: placing the player at the door)" if int(l.split()[0][1:]) <= first else "")
                 for l in INBOX.read_text().splitlines() if len(l.split()) > 1 and l.split()[1] == "teleport"] if INBOX.exists() else []
    text = ["QA run summary", f"setup commands: {len(setup)}"] + [f"  {s}" for s in setup]
    text.append(f"teleports: {len(teleports)}")
    text += [f"  {s}" for s in teleports]
    text.append(f"stuck (each place a walk stopped and the bot pressed Use or went round): {len(stuck)}")
    text += [f"  at {s['at']} walking to {s['goal']} (try {s['attempt'] + 1})" for s in stuck]
    doors = [t for t in trouble if t["kind"] == "door"]
    text.append(f"doors opened by stepping clear of the swing and pressing Use: {len(doors)}")
    text += [f"  leaf at {d['leaf']}, stood {d['stood']} out" for d in doors]
    for kind, label in (("crouched", "low gaps crouched through"), ("lined_up", "narrow gaps passed by lining up")):
        got = [t for t in trouble if t["kind"] == kind]
        text.append(f"{label}: {len(got)}")
        text += [f"  at {g['at']} walking to {g['goal']}" for g in got]
    gave_up = [t for t in trouble if t["kind"] in ("blocked_door", "blocked_spot")]
    text.append(f"places given up on and planned round: {len(gave_up)}")
    text += [f"  {g['kind'][8:]} at {g['at']} ({g['nodes']} walk nodes)" for g in gave_up]
    text.append(f"fly command (QA bot flight in place of Levitate): {len(flights)}")
    text += [f"  tic {f['tic']}: {f['result']}, from {f['from']} to {f['to']}" for f in flights]
    text.append(f"Levitate casts: {len(casts)} ({sum(1 for c in casts if c['ok'])} took effect); flights on Levitate: {len(levitated)}")
    text += [f"  tic {f['tic']}: {f['result']}, from {f['from']} to {f['to']}" for f in levitated]
    text.append(f"autokills: {len(kills)}")
    text += [f"  tic {k['tic']}: {k['class']} df {k['df']} at {k['at']}" for k in kills]
    (QA / "summary.txt").write_text("\n".join(text) + "\n")
    say({"ok": True, "setup": setup, "teleports": teleports, "stuck": stuck, "flights": flights, "casts": casts, "levitated": levitated,
         "autokills": len(kills), "file": str(QA / "summary.txt")})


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
        if "--load" in args:
            os.environ["DDQA_LOAD"] = str(Path(args[args.index("--load") + 1]).resolve())
        start("--dungeon" in args, args[args.index("--solo") + 1:] if "--solo" in args else None, "--levitate" in args)
    elif verb == "reach":
        say(reach(args[1], float(args[2]) if len(args) > 2 else 120))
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
