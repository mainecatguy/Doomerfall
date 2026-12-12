"""Magic 2 (Mark and Recall) in a paired run with both real games on quiet_run's private desktop.

usage: recall.py assemble | run | report | check
assemble: a review folder with this worktree's Daggerfall Unity build and batch 34's UZDoom, bridge and launcher (this
  card changed no native code), plus the play.bat demo.
run: starts outside Privateer's Hold with DRLA. Daggerfall's -dfrecalltest gives the classic Teleport spell, then marks
  a place in Privateer's Hold's dungeon, the wilderness and the nearest town, and recalls to each from somewhere else.
  The town anchor is saved with Doom's save command (through Doom's QA inbox, -ddqa), cleared, and loaded back before
  its Recall. Checks: each Mark sets an anchor of the right kind; each Recall puts Daggerfall's player at the anchor
  and Doom in the same area and pixel (the same dungeon) at Daggerfall's spot; the loaded anchor equals the saved one.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, and -norun (no native change, so a smoke check).
"""
import os
import argparse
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

REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\magic-recall"))
SOURCE = Path(os.environ.get("DD_SOURCE", r"D:\dev\DoomDaggerfall-loop\review\runtime-dungeons"))  # Data, converter, item and sprite packages.
BUILD = Path(os.environ.get("DD_BUILD", r"D:\dev\DoomDaggerfall-build"))
NATIVE = Path(os.environ["DD_NATIVE"]) if "DD_NATIVE" in os.environ else BUILD / "batch34"
UZ_BUILD = Path(os.environ["DD_UZ_BUILD"]) if "DD_UZ_BUILD" in os.environ else NATIVE / "uzdoom" / "Release"
SOUND = BUILD / "uzdoom-launcher" / "Release"
BRIDGE_DLL = Path(os.environ["DD_BRIDGE_DLL"]) if "DD_BRIDGE_DLL" in os.environ else NATIVE / "bridge" / "Release" / "doomerfall_bridge.dll"
LAUNCHER = Path(os.environ["DD_LAUNCHER"]) if "DD_LAUNCHER" in os.environ else NATIVE / "launcher" / "Release" / "doomerfall-launcher.exe"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", UZ_BUILD), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
        if (SOUND / dll).exists() and not (REVIEW / "uzdoom" / dll).exists():
            shutil.copy2(SOUND / dll, REVIEW / "uzdoom" / dll)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BRIDGE_DLL, plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    if not (REVIEW / "data").exists():
        shutil.copytree(SOURCE / "data", REVIEW / "data", ignore=shutil.ignore_patterns("work"))
    shutil.copy2(LAUNCHER, REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    mods = " ".join(f'--mod "{MODS / n}"' for n in DRLA)
    data = " ".join(f'--mod "%HERE%data\\{n}"' for n in DATA)
    dagger = GAME / "DAGGER"
    binds = ("--uzdoom-arg +bind --uzdoom-arg x --uzdoom-arg \"netevent df_cast\" --uzdoom-arg +bind --uzdoom-arg backspace --uzdoom-arg \"netevent df_spellbook\" "
             "--uzdoom-arg +bind --uzdoom-arg m --uzdoom-arg \"netevent df_travel\" --uzdoom-arg +bind --uzdoom-arg i --uzdoom-arg \"netevent df_inventory\"")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Magic 2: Mark and Recall, as in Daggerfall. Starts outside Privateer's Hold with DRLA. A few seconds in, a test hook\r\n"
        "rem puts Daggerfall's classic Teleport spell in your spellbook and raises Mysticism. Press Backspace for the spellbook and\r\n"
        "rem double click the spell: Daggerfall asks Set Anchor or Teleport. Set Anchor marks where you stand (one anchor, as in\r\n"
        "rem Daggerfall). Go somewhere else (into the dungeon, or fast travel), cast again and pick Teleport: both games take you\r\n"
        "rem back to the anchor. As in Daggerfall, the anchor is used up by the teleport. X casts your last spell again.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
        "set BINDS=\r\n"
        f"if not exist \"%HERE%play\\uzdoom.ini\" set BINDS={binds}\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" --iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {mods} {data} "
        "--mod \"%HERE%dfitems.pk3\" --mod \"%HERE%doomerfall.pk3\" --mod \"%HERE%doomerfall-drla.pk3\" --uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
        "--uzdoom-arg -config --uzdoom-arg \"%HERE%play\\uzdoom.ini\" --uzdoom-arg -savedir --uzdoom-arg \"%HERE%play\\saves\" --uzdoom-arg -dfbridgelog --uzdoom-arg \"%HERE%play\\uz.log\" "
        "--uzdoom-arg -ddtowncache --uzdoom-arg \"%HERE%data\\cache\" --uzdoom-arg -ddconverter --uzdoom-arg \"%HERE%data\\converter\\DungeonConverter.exe\" "
        f"--uzdoom-arg -ddarena2 --uzdoom-arg \"{dagger}\\ARENA2\" --uzdoom-arg -skill --uzdoom-arg 3 --uzdoom-arg +map --uzdoom-arg DDT{GROUP:05d} --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 --uzdoom-arg +i_pauseinbackground --uzdoom-arg 0 "
        f"--dfu-arg -dfbridgelog --dfu-arg \"%HERE%play\\df.log\" --dfu-arg -dfsynctest --dfu-arg \"{dagger}\" --dfu-arg -dfrecalltest --dfu-arg \"%HERE%play\\recall.log\" --dfu-arg \"%HERE%play\\qa\" --dfu-arg demo "
        "--dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800 %BINDS%\r\n",
        newline="")


def run(fail=False):
    d = REVIEW / ("run-fail" if fail else "run")
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    qa = d / "qa"
    qa.mkdir()
    uz_log, df_log, console, launcher, views = d / "uz.log", d / "df.log", d / "log-recall.txt", d / "launcher.log", d / "recall.log"
    uz = ["-noactivate", "-config", str(d / "uz.ini"), "-savedir", str(d / "saves"), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "-ddqa", str(qa), "+logfile", "recall", "+vid_fullscreen", "0", "+wipetype", "0", "+god",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"] + (["-dfquestmovefail", "travelonce"] if fail else [])
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfrecalltest", str(views), str(qa)] + (["fail"] if fail else []) + ["-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    command = [sys.executable, QUIET, "--timeout", "1300", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(d), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 1250
    try:
        while time.time() < end and proc.poll() is None:
            v = read(views)
            if "RECALLDONE" in v or any(k in read(console) for k in FATAL):
                time.sleep(3)
                break
            time.sleep(2)
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    report_fail() if fail else report()


def holds(dflog, case):
    """Every move hold must end on Doom's own end of move, and none of Doom's end reports may be ignored."""
    released = re.findall(r"quest move: position sync released, (.*)", dflog)
    early = [r for r in released if not r.startswith(("Doom arrived (reported at stage", "error: Doom could not reach"))]
    ignored = re.findall(r"ignored Doom's end of a move.*", dflog)
    case(released and not early and not ignored, f"every hold ended on Doom's end of move ({len(released)} releases, {len(early)} early: {early[:2]}, {len(ignored)} ignored ends)")


def report_fail():
    d = REVIEW / "run-fail"
    v, dflog = read(d / "recall.log"), read(d / "df.log")
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    walk = re.search(r"walk failstart: Doom moved (\d+) units", v)
    case(walk and int(walk.group(1)) >= 300, f"walked away from the mark in the same pixel ({walk and walk.group(0)})")
    before = re.search(r"recall fail: before RESULT kind (\w+) pixel (\w+) df_off ([\d.]+)", v)
    case(before and before.group(2) == "True" and float(before.group(3)) > 200, f"the failing Recall starts in the anchor's pixel, away from it ({before and before.group(0)})")
    case("quest move test:" in read(d / "uz.log") and re.search(r"quest move: FAILED at stage 1", read(d / "uz.log")), "Doom's first move failed (travel refused)")
    told = re.search(r'quest move: told the player "Teleport failed\. This shouldn\'t happen, please report a bug\."', dflog)
    case(told, "the player is told the teleport failed")
    case("spell move: Doom could not follow, the anchor is kept" in dflog, "Daggerfall logs that the anchor is kept")
    res = re.search(r"recall fail: target .*RESULT kind \w+ pixel \w+ df_off ([\d.]+) uz_area (\w+) uz_off ([\d.]+), anchor now (\S+)", v)
    case(res and res.group(4) != "none" and float(res.group(1)) > 200 and float(res.group(3)) < 64, f"after the failure the anchor is kept and the player stays where Doom is ({res and res.group(0)[-170:]})")
    ok = re.search(r"recall afterfail: target .*RESULT kind (\w+) pixel (\w+) df_off ([\d.]+) uz_area (\w+) uz_off ([\d.]+), anchor now (\S+)", v)
    case(ok and ok.group(1) == ok.group(2) == ok.group(4) == "True" and float(ok.group(3)) < 64 and float(ok.group(5)) < 64 and ok.group(6) == "none",
         f"the retry Recall in the same pixel arrives at the anchor in both games ({ok and ok.group(0)[-170:]})")
    holds(dflog, case)
    for line in v.splitlines():
        if "error" in line:
            print("test", line[:300])
    print(f"RESULT recall-fail: {sum(results)} passed, {len(results) - sum(results)} failed")


def mark_away(v, place):
    """Distance from the spot the player last arrived at (a setup move or a Recall) to the spot it marked: Doom space
    units indoors (must exceed 150), Daggerfall world units outdoors (must exceed 200)."""
    last = None
    for line in v.splitlines():
        if " arrived: DF " in line:
            last = line
        elif f"mark {place}: anchor [" in line and last:
            def spot(text):
                m = re.search(r"DF .*? context (\d+) pixel \S+ world ([\d.]+),([\d.]+) space (\S+),(\S+) \|", text)
                return m and (int(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4), m.group(5))
            a, b = spot(last), spot(line)
            if not a or not b:
                return None
            if b[0] == 1:
                return ((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5, 200, "world units outdoors"
            return ((float(a[3]) - float(b[3])) ** 2 + (float(a[4]) - float(b[4])) ** 2) ** 0.5, 150, "Doom units in the space"
    return None


def report():
    d = REVIEW / "run"
    v, c, dflog = read(d / "recall.log"), read(d / "log-recall.txt"), read(d / "df.log")
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    case(re.search(r"prepared: classic spell \d+ '[^']*', target CasterOnly", v), "the classic Teleport spell is in the spellbook, cast on yourself")
    for place, dungeon in (("dungeon", True), ("samedungeon", True), ("wilderness", False), ("sametown", False), ("town", False)):
        away = mark_away(v, place)
        case(away is not None and away[0] > away[1], f"  {place}: the anchor is away from where the player arrived ({away and f'{away[0]:.0f} > {away[1]}'} {away and away[2]})")
        mark = re.search(rf"mark {place}: anchor \[pixel (\d+),(\d+) [^]]*dungeon (\w+) building (\w+)", v)
        case(mark and (mark.group(3) == "True") == dungeon and mark.group(4) == "False", f"Mark in the {place} sets the anchor ({mark and mark.group(0)})")
        prompt = re.search(rf"mark {place}: Doom showing the prompt (\w+)", v)
        print(f"  Doom showed the {place} Mark prompt: {prompt and prompt.group(1)}")
        res = re.search(rf"recall {place}: target .*RESULT kind (\w+) pixel (\w+) df_off ([\d.]+) uz_area (\w+) uz_off ([\d.]+), anchor now (\S+)", v)
        ok = res and res.group(1) == "True" and res.group(2) == "True" and float(res.group(3)) < 64 and res.group(4) == "True" and float(res.group(5)) < 64
        case(ok, f"Recall to the {place}: both games at the anchor ({res and res.group(0)[-160:]})")
        if place.startswith("same"):
            walk = re.search(rf"walk {place}: Doom moved (\d+) units", v)
            before = re.search(rf"recall {place}: before RESULT kind \w+ pixel (\w+) df_off ([\d.]+)", v)
            case(walk and int(walk.group(1)) >= 300 and before and before.group(1) == "True" and float(before.group(2)) > 200,
                 f"  {place}: walked away within the same area before the Recall ({walk and walk.group(0)}; {before and before.group(0)})")
        arrived = re.search(rf"recall {place} arrived: (.*)", v)
        if arrived:
            print("   ", arrived.group(1)[:300])
    holds(dflog, case)
    case("anchor cleared before load: True" in v, "the anchor was cleared before the load")
    after = re.search(r"after load: loaded (\w+) anchor (.*) same (\w+) player", v)
    case(after and after.group(1) == "True" and after.group(3) == "True", f"the loaded game has the saved town anchor ({after and after.group(0)[:200]})")
    save = re.findall(r"save[^\n]*(?:commit|done|written)[^\n]*", read(d / "uz.log"))
    print("save lines:", save[-3:])
    moves = re.findall(r"quest move: (?:arrived|FAILED)[^\n]*", read(d / "uz.log"))
    print("Doom move ends:", moves)
    for line in v.splitlines():
        if "error" in line:
            print("test", line[:300])
    for line in c.splitlines():
        if "Script error" in line or any(k in line for k in FATAL):
            print("uz", line[:200])
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds), kinds[:6])
    print("df spell move lines:", len(re.findall(r"spell move:", dflog)))
    print(f"RESULT recall: {sum(results)} passed, {len(results) - sum(results)} failed")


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
        body = read(log)
        print(label, "exit", code, "| lines", len(body.splitlines()), "| E1M1", "E1M1" in body, "| bridge lines", sum("bridge" in l.lower() for l in body.splitlines()),
              "| script errors", sum("Script error" in l for l in body.splitlines()), "| fatal", sum(any(k in l for k in FATAL) for l in body.splitlines()))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-file", str(REVIEW / "doomerfall.pk3"), "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run", "check", "report"))
ap.add_argument("--fail", action="store_true", help="run/report: Doom's first move fails (-dfquestmovefail travelonce); a same-pixel Recall fails, then is retried")
args = ap.parse_args()
if args.command == "run":
    run(args.fail)
elif args.command == "report":
    report_fail() if args.fail else report()
else:
    {"assemble": assemble, "check": check}[args.command]()
