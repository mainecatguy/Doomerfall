"""Dungeon action records Daggerfall decides (types 11 text, 12 riddle, 31 quest global), with both real games, minimized.

usage: run_paired.py take | load | check   [--root DIR] [--text N] [--demo]
--demo (with take): the review demo on the user's desktop. The player answers the riddle (it is 5406: "one").
take: in Daggerfall (the town map), stand-in records with the real values: quest globals 36 and 43, a text (index N,
      default 4: text 8604), the riddle 5406 answered wrong then right; then a synchronized autosave. See harness.zs.
load: loads that autosave in fresh copies of both games: global 36 must still be set, triggering it again must not
      change anything, and the riddle's chain must still be done.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set (the engine change stays inactive).
--root is a folder made by scripts/play/install.py (default: the review demo folder). Logs go to <root>/test.
Every program starts through quiet_run.py, except the --demo run, which is meant to be seen.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else Path(r"D:\dev\DoomDaggerfall-loop\review\dungeon-actions")
TEXT = sys.argv[sys.argv.index("--text") + 1] if "--text" in sys.argv else "4"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
DEMO = "--demo" in sys.argv  # the review demo: visible, the player answers (run with take)
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def harness(runs, load):
    text = (HERE / "harness.zs").read_text().replace("@LOADRUN@", "1" if load else "0").replace("@TEXTINDEX@", TEXT).replace("@DEMO@", "1" if DEMO else "0")
    path = runs / "harness.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "DAHarness" }\n')
    return path


def run(name):
    runs = ROOT / "test"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    if name == "take":
        for old in saves.glob("*.zds"):
            old.unlink()
    autosaves = sorted(saves.glob("auto*.zds"), key=lambda p: p.stat().st_mtime)
    if name == "load" and not autosaves:
        sys.exit("no autosave from the take run")
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    uz = ["-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3",
          "-ddtowncache", str(ROOT / "data" / "cache"), "-ddconverter", str(ROOT / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
    if name == "load":
        uz += ["-dfloadtest", f"resume:{autosaves[-1]}"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0",
          "-screen-width", "1280" if DEMO else "640", "-screen-height", "800" if DEMO else "360"]
    if not DEMO:
        df += ["-dfactiontest", "two,one", "36,43"]
    timeout = 600 if DEMO else 90
    quiet = [] if DEMO else [sys.executable, QUIET, "--timeout", str(timeout), "--"]
    command = quiet + [str(ROOT / "doomerfall-launcher.exe"), *([] if DEMO else ["--minimized"]), "--nodraw",
               "--uzdoom", str(ROOT / "uzdoom" / "uzdoom.exe"), "--dfu", str(ROOT / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [ROOT / "data" / n for n in DATA] + [ROOT / "dfitems.pk3", ROOT / "doomerfall.pk3", harness(runs, name == "load")]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = read(console)
        if "DLDONE" in body and not DEMO:  # the demo stays open until the player quits
            reason = "harness finished"
            time.sleep(2)
            break
        if any(k in body for k in FATAL) or re.search(r"[1-9]\d* errors?(, \d+ warnings?)? while (compiling|parsing)", body):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    body = read(console)
    for line in body.splitlines():
        if re.match(r"DL[A-Z]+ ", line) or any(k in line for k in FATAL):
            print("uz", line[:200])
    for line in read(uz_log).splitlines():
        if "actions:" in line or "save:" in line or "autosave committed" in line or "ui: " in line or re.search(r"load test", line, re.I):
            print("uz-bridge", line[:200])
    df_text = read(df_log)
    for line in df_text.splitlines():
        if "dungeon actions:" in line or "actiontest:" in line or "ui: menu" in line or "error" in line:
            print("df", line[:240])
    kinds = sorted({l[:150] for l in read(ROOT / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds))
    for line in kinds[:5]:
        print("  ", line)

    # Daggerfall's side.
    checks = []
    if name == "take":
        checks = [
            ("quest global 36 set by its record", "dungeon actions: quest global 36 set" in df_text),
            ("quest global 43 set by its record", "dungeon actions: quest global 43 set" in df_text),
            ("each global was set once (not already set)", ", it was already set" not in df_text),
            ("the text showed in Doom", re.search(r"record 990011 type 11.*\n(.*\n)*.*actiontest: message box shown in Doom", df_text) is not None),
            ("the wrong answer was refused", 'record 990012 answer "two" refused' in df_text),
            ("the right answer was accepted", 'record 990012 answer "one" accepted' in df_text),
            ("Doom heard the answer", "actions: record 990012 answered" in read(uz_log)),
        ]
    elif name == "load":
        before = df_text.split("dungeon actions: record 990036")[0]  # the globals line logged after the load, before the new trigger
        loaded = re.findall(r"actiontest: globals (.*)", before)
        checks = [
            ("after the load globals 36 and 43 are set", bool(loaded) and "36=1" in loaded[-1] and "43=1" in loaded[-1]),
            ("triggering 36 again after the load changes nothing", "quest global 36 set, it was already set" in df_text),
        ]
    checks.append(("Doom's harness passed", "DLDONE passed" in body))
    bad = 0
    for what, ok in checks:
        print("PASS" if ok else "FAIL", what)
        bad += not ok
    return bad


def check():
    """DOOM.WAD E1M1 without the bridge, stock and with the DRLA set: the change is inactive there."""
    bad = 0
    runs = ROOT / "test"
    runs.mkdir(parents=True, exist_ok=True)
    for tag, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA] + [str(ROOT / "doomerfall.pk3")])):
        log = runs / f"check-{tag}.txt"
        args = [sys.executable, QUIET, "--timeout", "30", "--", str(ROOT / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                "-config", str(runs / f"check-{tag}.ini"), "-noautoload", "-stdout", "+map", "E1M1",
                "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+wait 350; quit"]
        if mods:
            args[args.index("-noautoload"):args.index("-noautoload")] = ["-file", *mods]
        body = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
        log.write_text(body)
        ok = "E1M1 - Hangar" in body and not any(k in body for k in FATAL) and "dfaction" not in body
        print("PASS" if ok else "FAIL", f"E1M1 {tag}")
        bad += not ok
    return bad


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what in ("take", "load"):
        sys.exit(1 if run(what) else 0)
    if what == "check":
        sys.exit(1 if check() else 0)
    sys.exit(__doc__)
