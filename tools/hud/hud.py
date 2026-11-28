"""Paired screenshots and rectangle log of the Doomerfall HUD, with both real games through the launcher, minimized.
Based on tools/questfaces/faces.py.

usage: hud.py assemble | update | run NAME [WIDTH HEIGHT [MAP]] | rects NAME... | check
assemble: builds the review folder from this worktree's builds (tools/hud/build_native.py and a Unity build).
update:   copies only fresh builds and the mod into the review folder.
run:      paired session (-dfhudshots, DoomerfallHudShotsTest.cs) with rectangles logged (+dd_hudrects 1). Doom takes a
          screenshot every 4 seconds, walks over an ammo pickup, and at the end shrinks the view (screenblocks 8).
rects:    checks the logged rectangles of those runs against the goal's regions and for overlaps.
check:    DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, plus the -norun startup check.
"""
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\hud")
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
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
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


def run(name, width="1920", height="1080", map_name=f"DDT{GROUP:05d}"):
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
    steps = ["wait 350"]
    for i in range(14):
        if i in (3, 4):
            steps += ["summon Clip", "+forward", "wait 12", "-forward", "wait 8"]
        if i == 11:
            steps += ["screenblocks 8", "wait 20"]
        steps += ["screenshot", "wait 140"]
    uz = ["-noactivate", "-config", str(runs / "uz.ini"), "-savedir", str(shots), "-shotdir", str(shots), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(cache), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+wipetype", "0", *UNFOCUSED, "+dd_hudrects", "1", "+crosshair", "1", "+screenshot_dir", str(shots),
          # A minimized UZDoom renders at 320x200; a custom scale size gives full-size screenshots.
          "+vid_scalemode", "5", "+vid_scale_customwidth", width, "+vid_scale_customheight", height, "+screenshot_type", "png",
          "+map", map_name, "+" + ";".join(steps)]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfhudshots", "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    timeout = 120
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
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
        if any(k in body for k in FATAL) or re.search(r"[1-9]\d* errors?, \d+ warnings? while compiling", body):
            reason = "fatal"
            break
        if time.time() > start + 75:
            reason = "done"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    for line in read(console).splitlines():
        if any(k in line for k in FATAL) or "Picked up" in line:
            print("uz", line[:220])
    for line in read(uz_log).splitlines():
        if re.search(r"hud:|faces:", line):
            print("uz-bridge", line[:160])
    for line in read(df_log).splitlines():
        if re.search(r"hud test|hud: published|Exception", line):
            print("df", line[:200])
    print("rect lines:", sum(line.startswith("DDHUD ") for line in read(console).splitlines()))
    print("screenshots:", len(list(shots.glob("*.png"))))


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


# The goal's table, in 1080-line pixels: element -> (x from, x to, y from, y to) its centre must lie in.
REGIONS = {"face1": (8, 164, 8, 128), "face2": (8, 164, 136, 256), "compass": (666, 1254, 4, 60), "message": (610, 1310, 72, 420),
           "portrait": (8, 128, 912, 1072), "barHP": (140, 200, 906, 1068), "barST": (200, 260, 906, 1068), "barMP": (260, 316, 906, 1068),
           "textHP": (328, 458, 927, 969), "textST": (328, 458, 969, 1011), "textMP": (328, 458, 1011, 1053),
           "weapon": (1295, 1412, 936, 997), "ammoIcon5": (1314, 1406, 1000, 1062), "weaponName": (1416, 1720, 958, 998),
           "ammoName": (1416, 1720, 1004, 1044), "magazine": (1720, 1825, 958, 998), "pool": (1720, 1825, 1004, 1044),
           "ammoIcon4": (1844, 1908, 970, 1034)}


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
        for what, (x0, x1, y0, y1) in REGIONS.items():
            # Right group: x is measured from the right edge, the centre group from the middle (16:9 here, so no shift).
            for x, y, w, h in boxes.get(what, ()):
                cx, cy = (x + w / 2) / unit, (y + h / 2) / unit
                if not (x0 <= cx <= x1 and y0 <= cy <= y1) or x < 0 or y < 0 or x + w > width or y + h > height:
                    problems.append(f"out of region: {what} {(x, y, w, h)}")
        # Every pair of different elements, over every rectangle either ever had (stricter than frame by frame).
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
    elif what == "run":
        run(*sys.argv[2:])
    else:
        {"assemble": assemble, "update": update, "check": check}[what]()
