"""Luck drops on guard kills (owner 2026-11-27: "yes why wouldn't guards roll?").

usage: luck_guard.py assemble <source review folder> | playbat | run <luck> | save | reload <luck> | check
save: town start, walk into the tavern, autosave there before any guard call (review\\luck-mix-guards\\run\\guard-saves).
reload: a fresh launch loads that save, calls the guards twice and kills them, then loads the save again in the same
process and repeats; both passes must give the same running numbers, seeds and rolls (the count follows the save).
assemble builds review\\luck-mix-guards from a paired review folder that has the town data (data, dfitems.pk3, a
portable Daggerfall Unity, for example review\\town-corpses) with this checkout's UZDoom
(D:\\dev\\DoomDaggerfall-build\\uzdoom-items), launcher, bridge, Daggerfall Unity build and doomerfall.pk3, and writes
the demo play.bat. The folder also has tools/fixed_drops/paired.py's play layout, so tools/luck/luck_paired.py can use it.
run: town start at noon with DRLA, Daggerfall's -dfguardtest (it calls the guards inside the Gothway tavern) and
-dflucktest <luck>, and -dfguardtwice (8 s after the first call, it calls them again in the same tavern);
the harness (luck_guard.zs) kills each guard bot that comes in. Wrap it in quiet_run.py.
Checks: two calls, running numbers 0..n-1 across both; guards of both calls killed; no two guards share a Luck seed;
guards were killed; every guard death logged exactly one Luck roll naming the Luck; a guard drops exactly when
roll < Luck/200; one Luck drop and one tiered pickup per drop roll.
check runs DOOM.WAD E1M1 with no bridge, stock and with DRLA (tools/town_corpses' check, on this folder).
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "town_corpses"))
import town_corpses as tc  # noqa: E402  (its launch arguments, tavern door and E1M1 check)

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\luck-mix-guards")
tc.REVIEW = REVIEW
KILL = re.compile(r"DFAMMO luck kill (\S+) luck (\d+) roll ([\d.]+) (drop|none)")
DROP = re.compile(r"DFAMMO luck drop (\w+) tier (\d+) at (-?\d+) (-?\d+) luck (\d+)")


def assemble(source):
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data", "dfu"):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
    shutil.copytree(source / "data", REVIEW / "data")
    shutil.copytree(tc.BUILD / "uzdoom-items" / "Release", REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ilk", "*.lib", "*.exp", "*.ini"))
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("Player*.log", "*.pdb"))
    shutil.copy2(source / "dfitems.pk3", REVIEW / "dfitems.pk3")
    for name in ("launcher", "bridge"):
        out = tc.BUILD / f"luckmix-{name}"
        subprocess.check_call(["cmake", "-S", str(REPO / name), "-B", str(out), "-G", "Visual Studio 18 2026", "-A", "x64"], stdout=subprocess.DEVNULL)
        subprocess.check_call(["cmake", "--build", str(out), "--config", "Release", "--parallel", "6"], stdout=subprocess.DEVNULL)
    shutil.copy2(tc.BUILD / "luckmix-launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(tc.BUILD / "luckmix-bridge" / "Release" / "doomerfall_bridge.dll", plugins)
    shutil.copy2(source / "dfu" / "Portable.txt", REVIEW / "dfu")
    shutil.copytree(source / "dfu" / "PortableAppdata", REVIEW / "dfu" / "PortableAppdata", dirs_exist_ok=True)
    # Not install.isolate_registry: with that key this town start made Daggerfall exit with code 1 at startup
    # (2026-11-28, four tries); the copied PortableAppdata settings work with the stock key, as in review\\town-corpses.
    build =REPO / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.check_call([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    lines = [
        "rem Luck drops: the dungeon ammo mix, and guard kills roll too (owner, 2026-11-27). Town start with DRLA, 1280x800 window.",
        "rem Luck 100 (play.bat, test only: -dflucktest sets Daggerfall's Luck): every placed monster or town guard that dies",
        "rem has a 50% chance to drop one small ammo pickup. Bullets are most common, then shells, rockets less often, cells",
        "rem rarely (30 / 25 / 10 / 3). Steal or attack someone in town to call the guards, kill them: about half drop ammo.",
        "rem Summoned and revived monsters still never drop anything.",
    ]
    notes = {"play.bat": lines, "play-normal.bat": ["rem The same, with your character's own Luck (no test Luck)."],
             "play-guards.bat": ["rem Luck 100 at noon, and Daggerfall calls the guards (test only: -dfguardtest) as soon as you walk",
                                 "rem into a shop, tavern or house. Kill them: each has a 50% chance to drop one small ammo pickup."]}
    for name, extra in (("play.bat", ["-dflucktest", "100"]), ("play-normal.bat", []),
                        ("play-guards.bat", ["-dflucktest", "100", "-dftownhour", "12", "-dfguardtest"])):
        play = REVIEW / "play"
        command = tc.launch_args(play, tc.size_args(1280, 800) + ["+i_pauseinbackground", "0"], ["-dfmute"] + extra, False)
        line = " ".join(f'"{a}"' if " " in a or "\\" in a else a for a in command).replace(str(REVIEW) + "\\", "%HERE%")
        note = notes[name]
        (REVIEW / name).write_text("@echo off\r\n" + "\r\n".join(note) + "\r\n"
                                   "set \"HERE=%~dp0\"\r\nif not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
                                   f"start \"\" {line}\r\n", newline="")


SAVES = REVIEW / "run" / "guard-saves"
RESUME = SAVES / "resume.zds"


def launch(name, mode, df, luck=None):
    """Runs one paired game with luck_guard.zs in this mode; returns (run folder, console text, end reason)."""
    runs = REVIEW / "run" / name
    shutil.rmtree(runs, ignore_errors=True)
    (runs / "qa").mkdir(parents=True)
    inbox = runs / "qa" / "inbox.txt"
    inbox.write_text("")
    SAVES.mkdir(parents=True, exist_ok=True)
    harness = runs / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "luck_guard.zs").read_text().replace("@DOOR@", ", ".join(tc.tavern_door()[3:8])).replace("@MODE@", mode))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "LGHarness" }\n')
    console = runs / "log-console.txt"
    uz = ["-ddqa", str(inbox.parent), "-noactivate", "-nosound", "-noautoload", "-file", str(harness), "+logfile", "console", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+dd_debugmessages", "0"] + tc.size_args(1280, 800)
    if mode == "reload":
        uz += ["-dfloadtest", "resume:" + str(RESUME), "+dd_ui_test_hold", "1"]
    command = [str(SAVES) if a == str(runs / "saves") else a for a in tc.launch_args(runs, uz, df, True)]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end, reloaded = "timeout", time.time() + 420, False
    try:
        while time.time() < end and proc.poll() is None:
            time.sleep(0.2)
            body = tc.read(console)
            if any(k in body for k in tc.FATAL):
                reason = "fatal"
                break
            if "LGPASS 1" in body and not reloaded:  # load the same save again in this process
                reloaded = True
                with open(inbox, "a") as f:
                    f.write(f"s0 con load {RESUME.name}\n")  # load takes a bare name in -savedir (SAVES)
            if "LGDONE" in body:
                reason = "done"
                time.sleep(1)
                break
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    body = tc.read(console)
    for line in body.splitlines():
        if line.startswith("LG") or line.startswith("DFAMMO luck") or any(k in line for k in tc.FATAL):
            print(line[:200])
    return runs, body, reason


def save():
    """A town start at noon that walks into the tavern and autosaves there before any guard is called."""
    for old in SAVES.glob("*.zds"):
        old.unlink()
    runs, body, reason = launch("guard-save", "save", ["-dfmute", "-dftownhour", "12"])
    newest = max(SAVES.glob("auto*.zds"), key=lambda p: p.stat().st_mtime, default=None)
    ok = reason == "done" and "LGSAVE DDS" in body and newest is not None
    if newest is not None:
        shutil.copy2(newest, RESUME)
    print("saved", newest, "->", RESUME)
    print("RESULT", "PASS" if ok else "FAIL")


def guard_rolls(body, dfl):
    """Per Doom kill: (seed, roll); and Daggerfall's running numbers in order."""
    seeds = [int(s) for s in re.findall(r"^LGKILL .* seed (-?\d+)", body, re.M)]
    rolls = [float(r) for c, l, r, d in KILL.findall(body) if c == "guard"]
    numbers = [int(n) for n in re.findall(r"guards: sent \S+ \(\d+ of \d+, number (\d+) in ", dfl)]
    return list(zip(seeds, rolls)), numbers


def reload(luck):
    """Fresh launch loads the tavern save, calls guards twice and kills them; then loads the same save again in the
    same process and does it again. Both passes must give the same running numbers, seeds and rolls."""
    if not RESUME.exists():
        sys.exit("run luck_guard.py save first")
    df = ["-dfmute", "-dfguardtest", "-dfguardtwice", "-dflucktest", str(luck)]
    runs, body, reason = launch(f"guard-reload{luck}", "reload", df)
    dfl = tc.read(runs / "df.log")
    cut, dcut = body.find("LGPASS 1"), [m.start() for m in re.finditer(r"guardtest: a save loaded", dfl)]
    two = len(dcut) >= 2
    first = guard_rolls(body[:cut], dfl[dcut[0]:dcut[-1]] if two else dfl)
    second = guard_rolls(body[cut:], dfl[dcut[-1]:] if two else "")
    print("pass 1 numbers", first[1], "kills", first[0])
    print("pass 2 numbers", second[1], "kills", second[0])
    n1 = first[1]
    a, b = sorted(first[0]), sorted(second[0])
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    checks = [
        ("run ended normally after two passes", reason == "done" and cut >= 0 and "LGDONE kills" in body),
        (f"the save was loaded twice ({len(dcut)} loads)", len(dcut) >= 2 and "ledger restored" in dfl),
        ("pass 1 numbers run 0..n-1 across two calls", n1 == list(range(len(n1))) and len(n1) > 0),
        ("pass 2 numbers start over at 0 after the reload", second[1] == list(range(len(second[1]))) and len(second[1]) > 0),
        ("both passes killed guards", len(a) > 0 and len(b) > 0),
        ("every guard in the smaller pass has the same seed and roll in the other", all(x in big for x in small)),
        ("no seed repeats within a pass", len({s for s, _ in a}) == len(a) and len({s for s, _ in b}) == len(b)),
    ]
    for label, ok in checks:
        print("PASS" if ok else "FAIL", label)
    print("RESULT", "PASS" if all(ok for _, ok in checks) else "FAIL")


def run(luck):
    df = ["-dfmute", "-dftownhour", "12", "-dfguardtest", "-dfguardtwice", "-dflucktest", str(luck)]
    runs, body, reason = launch(f"guard{luck}", "kill", df)
    kills = len(re.findall(r"^LGKILL ", body, re.M))
    deaths = len(re.findall(r"^LGDIED ", body, re.M))
    rolls = [(c, int(l), float(r), d == "drop") for c, l, r, d in KILL.findall(body) if c == "guard"]
    drops = DROP.findall(body)
    pickups = len(re.findall(r"^LGPICKUP DFAmmo_", body, re.M))
    p = min(luck, 100) / 200
    seeds = [int(s) for s in re.findall(r"^LGKILL .* seed (-?\d+)", body, re.M)]
    dfl = tc.read(runs / "df.log")
    calls = [int(n) for n in re.findall(r"guards: sent \S+ \(1 of (\d+),", dfl)]
    numbers = [int(n) for n in re.findall(r"guards: sent \S+ \(\d+ of \d+, number (\d+) in ", dfl)]
    print("guard calls", calls, "numbers", numbers, "seeds", seeds)
    checks = [
        (f"guards were called twice in the building ({len(calls)} calls)", len(calls) == 2 and "called SpawnCityGuards(true) again" in dfl),
        ("running numbers count on across the calls", numbers == list(range(sum(calls)))),
        ("guards from both calls were killed", len(seeds) > (calls[0] if calls else 0)),
        (f"no two guards share a Luck seed ({len(set(seeds))} distinct of {len(seeds)})", seeds and 0 not in seeds and len(set(seeds)) == len(seeds)),
        ("run ended normally", reason == "done" and "LGDONE kills" in body),
        ("guards were killed", kills > 0 and deaths >= kills),
        (f"one Luck roll per guard death ({len(rolls)} rolls, {deaths} deaths)", len(rolls) == deaths),
        (f"every roll names Luck {luck}", all(x[1] == luck for x in rolls)),
        ("a guard drops exactly when roll < Luck/200", all(x[3] == (x[2] < p) for x in rolls)),
        (f"one Luck drop per drop roll ({len(drops)} drops)", len(drops) == sum(x[3] for x in rolls)),
        (f"a tiered pickup spawned for each Luck drop ({pickups} pickups)", pickups >= len(drops)),
    ]
    for label, ok in checks:
        print("PASS" if ok else "FAIL", label)
    print("RESULT", "PASS" if all(ok for _, ok in checks) else "FAIL")


if __name__ == "__main__":
    argv = sys.argv
    command = argv[1] if len(argv) > 1 else ""
    if command == "assemble" and len(argv) > 2:
        assemble(Path(argv[2]))
    elif command == "run" and len(argv) > 2:
        run(int(argv[2]))
    elif command == "save":
        save()
    elif command == "reload" and len(argv) > 2:
        reload(int(argv[2]))
    elif command == "playbat":
        write_demo()
    elif command == "check":
        tc.check()
    else:
        sys.exit(__doc__)
