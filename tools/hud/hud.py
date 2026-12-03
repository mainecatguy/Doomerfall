"""Paired screenshots and rectangle log of the Doomerfall HUD, with both real games through the launcher, minimized.
Based on tools/questfaces/faces.py.

usage: hud.py assemble | update | mod | names WIDTH HEIGHT | walk | drain | saveload | death | run NAME [WIDTH HEIGHT [MAP]] | rects NAME... | check
assemble: builds the review folder from this worktree's builds (tools/hud/build_native.py and a Unity build).
update:   copies only fresh builds and the mod into the review folder.
mod:      rebuilds only the mod in the review folder.
names:    run with long weapon and ammo names (dd_hudlongnames), then the messages in the Doom font (dd_hud_dffont 0).
run:      paired session (-dfhudshots, DoomerfallHudShotsTest.cs) with rectangles logged (+dd_hudrects 1). Doom takes a
          screenshot every 4 seconds, walks over an ammo pickup, and at the end shrinks the view (screenblocks 8).
rects:    checks the logged rectangles of those runs against the goal's regions and for overlaps.
walk:     through a building door and the dungeon door and back (tools/overworld/door_harness.zs).
saveload: saves inside a building, then a second session loads it.
death:    kills the player and takes screenshots of what follows.
check:    DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, plus the -norun startup check.
"""
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\hud-3")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch18-stage")  # Data, sprite package.
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
UZ_BUILD = BUILD / "uzdoom-hud" / "Release"
SOUND = BUILD / "uzdoom-launcher" / "Release"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", 'Script error, "doomerfall')
UNFOCUSED = ["+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0"]


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def update():
    if (REVIEW / "uzdoom").exists():
        shutil.rmtree(REVIEW / "uzdoom")
    shutil.copytree(UZ_BUILD, REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
        shutil.copy2(SOUND / dll, REVIEW / "uzdoom" / dll)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("*.pdb", "*.ini"), dirs_exist_ok=True)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / "bridge-hud" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    shutil.copy2(BUILD / "launcher-hud" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    mod()


def mod():
    for extra, pk3 in (([], "doomerfall.pk3"), (["--drla"], "doomerfall-drla.pk3")):
        subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), *extra, str(REVIEW / pk3)])


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    if (REVIEW / "data").exists():
        shutil.rmtree(REVIEW / "data")
    shutil.copytree(SOURCE / "data", REVIEW / "data", ignore=shutil.ignore_patterns("work"))
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    update()
    print("assembled", REVIEW)


def run(name, width="1920", height="1080", map_name=f"DDT{GROUP:05d}", seconds=75, steps=None, extra_uz=(), extra_mods=(), until=None, every=None, at=(), df_test="-dfhudshots"):
    seconds = int(seconds)
    runs = REVIEW / "run" / name
    if runs.exists():
        shutil.rmtree(runs)
    shots = runs / "shots"
    shots.mkdir(parents=True)
    cache = REVIEW / "data" / "cache"
    shutil.copy(SOURCE / "data" / "cache" / f"T{GROUP:05d}.ddt", cache)
    uz_log, df_log, console, launcher = runs / "uz.log", runs / "df.log", runs / f"log-{name}.txt", runs / "launcher.log"
    # Console "wait" holds back the rest of the command line, so this is one straight timeline: 4 s steps, an ammo pickup walked
    # over (for a Doom message), and a smaller view at the end.
    timeline, steps = steps, ["wait 350"]
    for i in range(14):
        if i in (3, 4):
            steps += ["summon Clip", "+forward", "wait 12", "-forward", "wait 8"]
        if i == 11:
            steps += ["screenblocks 8", "wait 20"]
        steps += ["screenshot", "wait 140"]
    steps = timeline or steps
    uz = ["-noactivate", "-config", str(runs / "uz.ini"), "-savedir", str(shots), "-shotdir", str(shots), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(cache), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+wipetype", "0", *UNFOCUSED, "+dd_hudrects", "1", "+crosshair", "1", "+screenshot_dir", str(shots),
          # A minimized UZDoom renders at 320x200; a custom scale size gives full-size screenshots.
          "+vid_scalemode", "5", "+vid_scale_customwidth", width, "+vid_scale_customheight", height, "+screenshot_type", "png",
          "+map", map_name, *extra_uz]
    # The command-line timeline is dropped when the map changes, so runs that change maps or load send their commands through
    # the QA channel instead (dd_qa.cpp): a screenshot every `every` seconds once the HUD is on, and `at` (seconds, command).
    inbox, pending, began, last, sent = runs / "inbox.txt", sorted(at), None, 0, 0
    uz += ["-ddqa", str(runs)] if every else ["+" + ";".join(steps)]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), df_test, "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    timeout = seconds + 45
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3", *extra_mods]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, start = "timeout", time.time()
    while time.time() < start + timeout + 3 and proc.poll() is None:
        time.sleep(0.5)
        body = read(console)
        if every:
            if began is None and "Doomerfall HUD on" in read(uz_log):
                began = time.time()
            due = []
            if began is not None and time.time() - last >= every:
                due, last = ["echo DTSHOT;screenshot"], time.time()
            while began is not None and pending and time.time() - began >= pending[0][0]:
                due.append(pending.pop(0)[1])
            for line in due:
                sent += 1
                with open(inbox, "a", newline="\n") as f:
                    f.write(f"{sent} con {line}\n")
        if any(k in body for k in FATAL) or re.search(r"[1-9]\d* errors?, \d+ warnings? while compiling", body):
            reason = "fatal"
            break
        if until and until in read(console) + read(uz_log):
            time.sleep(4)
            reason = "reached " + until
            break
        if time.time() > start + seconds:
            reason = "done"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    for line in read(console).splitlines():
        if any(k in line for k in FATAL) or "Picked up" in line or line.startswith(("DTFAIL", "DTDONE", "DTARRIVE", "DTRETURN", "DTSAVE", "DTSHOT")):
            print("uz", line[:220])
    for line in read(uz_log).splitlines():
        if re.search(r"hud:|faces:|(save|load) \d+:|load test|death", line):
            print("uz-bridge", line[:160])
    for line in read(df_log).splitlines():
        if re.search(r"hud test|hud: published|Exception", line):
            print("df", line[:200])
    print("rect lines:", sum(line.startswith("DDHUD ") for line in read(console).splitlines()))
    print("screenshots:", len(list(shots.glob("*.png"))))


def names(width="1920", height="1080"):
    steps = ["wait 350"]
    for which in (0, 1, 2, 3):
        steps += [f"dd_hudlongnames {which}", "wait 70", "screenshot", "wait 100", "screenshot", "wait 100"]
    steps += ["dd_hud_dffont 0", "summon Clip", "+forward", "wait 12", "-forward", "wait 35", "screenshot", "wait 35"]
    run(f"names{height}", width, height, steps=steps)


def lump(path, wanted):
    """One lump of a .ddt cache file."""
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        for name, raw, packed in heads:
            data = f.read(packed)
            if name == wanted:
                return zlib.decompress(data).decode() if raw else ""
    return ""


def harness(mode):
    """tools/overworld/door_harness.zs for the test town's first building door and its dungeon door, plus a line in the
    console for each map, so screenshots can be matched to places."""
    doors = [l.split() for l in lump(SOURCE / "data" / "cache" / f"T{GROUP:05d}.ddt", "DDDOORS").splitlines() if l.strip()]
    # A tavern, temple or guild hall: a home or shop greets with a Daggerfall message box that holds the game until closed.
    listed = subprocess.run([str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "--group", str(GROUP), "--list-buildings", "--out",
                             str(REVIEW / "run" / "build"), "--arena2", str(GAME / "DAGGER" / "ARENA2")], capture_output=True, text=True, timeout=60).stdout
    types = {p[1]: p[2] for p in (l.split() for l in listed.splitlines() if l.startswith("BUILDING"))}
    quiet = [d for d in doors if d[0] == "0" and types.get(d[1]) in ("Tavern", "Temple", "GuildHall")]
    print("building door:", types.get(quiet[0][1]), quiet[0][1])
    chosen = [quiet[0], next(d for d in doors if d[0] == "1")]
    with zipfile.ZipFile(REVIEW / "data" / "privateershold_doors.pk3") as z:
        way_out = next(l.split()[1:] for l in z.read("DDDUNGN").decode().splitlines() if l.startswith("exit"))
    text = (REPO / "tools" / "overworld" / "door_harness.zs").read_text()
    text = text.replace("@DOORS@", ", ".join(v for d in chosen for v in d[3:8])).replace("@EXITS@", ", ".join(way_out)).replace("@MODE@", mode)
    # The building's landing faces its door, so the exit list counts only in the dungeon.
    text = text.replace("EXITS.Size() >= FIELDS", 'level.MapName ~== "MAP01"')
    # Doors wait until Daggerfall is playing; each stay is long enough for a screenshot.
    text = text.replace("if (inside || level.maptime < 4) break;", 'if (inside || level.maptime < 70 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3 || CVar.FindCVar("dd_ui_test_hold").GetInt()) break;')
    text = text.replace("st.timer == 24)", "st.timer == 150)").replace("st.timer == 28)", "st.timer == 154)").replace("st.timer > 40 &&", "st.timer > 166 &&")
    path = REVIEW / "run" / f"harness-{mode}.pk3"
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "DTHarness" }\n')
    return path


def walk():
    """Through a building door and the dungeon door, and out again, with the HUD."""
    run("walk", seconds=80, every=2, extra_mods=[harness("route")], until="DTDONE")


def saveload():
    """Saves inside a building, then a second session loads that save."""
    pack = harness("save")
    run("save", seconds=60, every=2, extra_mods=[pack], until="change autosave committed")
    saves = sorted((REVIEW / "run" / "save" / "shots").rglob("*.zds"))
    if not saves:
        sys.exit("no autosave")
    kept = REVIEW / "run" / "resume.zds"
    shutil.copy2(saves[-1], kept)
    run("load", seconds=55, every=2, extra_mods=[pack], extra_uz=["-dfloadtest", f"resume:{kept}", "+dd_ui_test_hold", "1"])


def death():
    run("death", seconds=50, every=2, at=[(18, "kill")])


def drain():
    """Damage and healing, with screenshots during and after the bar's change."""
    steps = ["wait 350", "screenshot", "wait 35", "take health 40", "wait 10", "screenshot", "wait 12", "screenshot", "wait 70", "screenshot",
             "wait 35", "give health", "wait 10", "screenshot", "wait 12", "screenshot", "wait 70", "screenshot", "wait 35"]
    run("drain", seconds=55, steps=steps)


def check():
    runs = REVIEW / "run" / "check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"{label}.ini"), "-nosound", "-noautoload", "-skill", "3", "-file", *mods, str(REVIEW / "doomerfall.pk3"), "+logfile", f"check-{label}",
                   *UNFOCUSED, "+screenshot_type", "png", "+screenshot_dir", str(runs / label), "+map", "E1M1", "+wait 105;screenshot;wait 10;quit"]
        (runs / label).mkdir(exist_ok=True)
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "exit", code, "| lines", len(body.splitlines()), "| fatal", sum(any(k in l for k in FATAL) for l in body.splitlines()), "| E1M1 entered", "E1M1" in body)
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-stdout"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


# The goal's layout, in 1080-line pixels: element -> (x from, x to, y from, y to) its centre must lie in.
REGIONS = {"face1": (8, 164, 8, 128), "face2": (8, 164, 136, 256), "compass": (666, 1254, 4, 60), "message": (610, 1310, 72, 420),
           "portrait": (8, 128, 912, 1072), "barHP": (140, 163, 895, 1068), "barFT": (183, 206, 895, 1068), "barMP": (226, 249, 895, 1068),
           "textHP": (260, 390, 927, 969), "textFT": (260, 390, 969, 1011), "textMP": (260, 390, 1011, 1053),
           "weapon": (1165, 1273, 950, 1006), "ammoIcon5": (1173, 1265, 1007, 1061), "weaponName": (1294, 1714, 958, 998),
           "ammoName": (1294, 1714, 1014, 1054), "magazine": (1720, 1825, 958, 998), "pool": (1720, 1825, 1014, 1054),
           "ammoIcon4": (1844, 1908, 974, 1038)}
# Each picture and the name on its row.
ROWS = (("weapon", "weaponName"), ("ammoIcon5", "ammoName"))


def rects(*names):
    for name in names:
        boxes, size = {}, None
        for line in read(REVIEW / "run" / name / f"log-{name}.txt").splitlines():
            if line.startswith("DDHUD "):
                _, size, what, x, y, w, h = line.split()
                boxes.setdefault(what, set()).add((int(x), int(y), int(w), int(h)))
        width, height = map(int, size.split("x"))
        unit = height / 1080
        problems = [f"never drawn: {what}" for what in REGIONS if what not in boxes]
        right = ("weapon", "ammoIcon5", "weaponName", "ammoName", "magazine", "pool", "ammoIcon4")
        for what, (x0, x1, y0, y1) in REGIONS.items():
            # Right group: x is measured from the right edge, the centre group from the middle, the rest from the left.
            shift = 1920 - width / unit if what in right else 960 - width / 2 / unit if what in ("compass", "message") else 0
            for x, y, w, h in boxes.get(what, ()):
                cx, cy = (x + w / 2) / unit + shift, (y + h / 2) / unit
                if not (x0 <= cx <= x1 and y0 <= cy <= y1) or x < 0 or y < 0 or x + w > width or y + h > height:
                    problems.append(f"out of region: {what} {(x, y, w, h)}")
        # Every pair of different elements, over every rectangle either ever had (stricter than frame by frame).
        for what in ("barHP", "barFT", "barMP"):
            for x, y, w, h in boxes.get(what, ()):
                if abs(w - 4 * height / 200) > 1 or abs(h - 32 * height / 200) > 1:
                    problems.append(f"not Daggerfall's bar size: {what} {w}x{h}")
        for picture, label in ROWS:
            middles = [sorted({(y + h / 2) / unit for x, y, w, h in boxes.get(what, ())}) for what in (picture, label)]
            if any(abs(p - n) > 1.5 for p in middles[0] for n in middles[1]):
                problems.append(f"row not aligned: {picture} {middles[0]} / {label} {middles[1]}")
            # From the widest picture's right edge to the name's first letter (its rectangle has 3 of padding).
            gap = (min((x for x, y, w, h in boxes.get(label, ())), default=0) - max((x + w for x, y, w, h in boxes.get(picture, ())), default=0)) / unit + 3
            print(f"  margin {picture} -> {label}: {gap:.1f} at 1080 lines")
            if gap < 20:
                problems.append(f"margin under 20: {picture} / {label} {gap:.1f}")
        kinds = sorted(boxes)
        for i, a in enumerate(kinds):
            for b in kinds[i + 1:]:
                if any(p[0] < q[0] + q[2] - 1 and q[0] < p[0] + p[2] - 1 and p[1] < q[1] + q[3] - 1 and q[1] < p[1] + p[3] - 1
                       for p in boxes[a] for q in boxes[b]):
                    problems.append(f"overlap: {a} / {b}")
        print(name, size, "elements:", len(boxes), "problems:", len(problems))
        for what in kinds:
            print("  ", what, "x y w h", sorted(boxes[what])[-1], f"({len(boxes[what])} distinct)")
        for problem in problems[:20]:
            print("  !!", problem)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "rects":
        rects(*sys.argv[2:])
    elif what == "names":
        names(*sys.argv[2:])
    elif what == "run":
        run(*sys.argv[2:])
    else:
        {"assemble": assemble, "update": update, "mod": mod, "check": check, "walk": walk, "drain": drain, "saveload": saveload, "death": death}[what]()
