"""Outdoor guards: a crime in town brings Daggerfall's city watch into Doom as hostile guard bots.

usage: outdoor_guards.py assemble <source review folder> | run NAME (pickpocket | spawner | watchman | hours) | check
assemble builds review\\outdoor-guards from a paired review folder (data, dfitems.pk3, portable Daggerfall Unity) with
this checkout's UZDoom (..\\DoomDaggerfall-build\\uzdoom), launcher, bridge, Daggerfall Unity build and doomerfall.pk3,
and writes the demo play.bat.
run pickpocket: town start at noon with DRLA; Daggerfall's -dfoutdoorguards pickpocket commits a failed pickpocket; the
  harness logs the guard bots and whether they close in, asks Daggerfall to rest (refused), goes into the tavern and
  out again (the guards must still be there), kills them all, lists corpses, and asks to rest again (allowed).
run spawner: the same with Daggerfall's FoeSpawner path (no tavern trip).
run watchman: the harness shoots a town watchman; a hostile guard bot must take his place; then as spawner.
run hours: as spawner, while Daggerfall raises its clock three hours; the city watch count must stay bounded.
check runs DOOM.WAD E1M1 with no bridge, stock and with DRLA.
Uses tools/town_corpses/town_corpses.py for the launch command and the tavern door.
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
import town_corpses as tc  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\outdoor-guards")
BUILD = REPO.parent / "DoomDaggerfall-build"
tc.REVIEW = REVIEW
read, FATAL = tc.read, tc.FATAL


def assemble(source):
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data", "dfu"):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
    shutil.copytree(source / "data", REVIEW / "data")
    shutil.copytree(BUILD / "uzdoom" / "Release", REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ilk", "*.lib", "*.exp"))
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("Player*.log", "*.pdb"))
    shutil.copy2(source / "dfitems.pk3", REVIEW / "dfitems.pk3")
    for name in ("launcher", "bridge"):
        out = BUILD / f"og-{name}"
        subprocess.check_call(["cmake", "-S", str(REPO / name), "-B", str(out), "-G", "Visual Studio 18 2026", "-A", "x64"], stdout=subprocess.DEVNULL)
        subprocess.check_call(["cmake", "--build", str(out), "--config", "Release", "--parallel", "6"], stdout=subprocess.DEVNULL)
    shutil.copy2(BUILD / "og-launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(BUILD / "og-bridge" / "Release" / "doomerfall_bridge.dll", REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64")
    shutil.copy2(source / "dfu" / "Portable.txt", REVIEW / "dfu")
    shutil.copytree(source / "dfu" / "PortableAppdata", REVIEW / "dfu" / "PortableAppdata", dirs_exist_ok=True)
    build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.check_call([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    play = REVIEW / "play"
    command = tc.launch_args(play, tc.size_args(1280, 800) + ["+i_pauseinbackground", "0"], ["-dfmute", "-dftownhour", "12"], False)
    line = " ".join(f'"{a}"' if " " in a or "\\" in a else a for a in command).replace(str(REVIEW) + "\\", "%HERE%")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Outdoor guards. Town start at noon with DRLA in a 1280x800 window.\r\n"
        "rem Shoot a watchman (a townsperson in guard armour): he becomes a hostile city watch guard bot with Daggerfall's\r\n"
        "rem guard sprite. Shoot a townsperson: Daggerfall calls the watch, and the guards come for you in Doom.\r\n"
        "rem Try to rest while they are near: Daggerfall refuses. Go into a building and out: they are still there.\r\n"
        "rem Kill them: each leaves Daggerfall's guard corpse, and rest works again.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
        f"start \"\" {line}\r\n", newline="")
    print("assembled", REVIEW)


def wait_for(path, pattern, seconds, start, proc):
    stop = time.time() + seconds
    while time.time() < stop and proc.poll() is None:
        m = re.search(pattern, read(path)[start:])
        if m:
            return m
        time.sleep(0.1)
    return None


def run(name, mode):
    runs = REVIEW / "run" / name
    shutil.rmtree(runs, ignore_errors=True)
    runs.mkdir(parents=True)
    saves = runs / "saves"
    saves.mkdir()
    (runs / "qa").mkdir()
    inbox = runs / "qa" / "inbox.txt"
    inbox.write_text("")
    harness = runs / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@MODE@", mode).replace("@DOOR@", ", ".join(tc.tavern_door()[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "OGHarness" }\n')
    console, uz_log, df_log = runs / "log-console.txt", runs / "uz.log", runs / "df.log"
    uz = ["-ddqa", str(inbox.parent), "-noactivate", "-nosound", "-noautoload", "-file", str(harness), "+logfile", "console", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+dd_debugmessages", "0"] + tc.size_args(1280, 800)
    df = ["-dfmute", "-dftownhour", "12", "-dfoutdoorguards", mode]
    timeout = 300 if mode == "watchman" else 180
    command = [sys.executable, tc.QUIET, "--timeout", str(timeout), "--"] + tc.launch_args(runs, uz, df, False)
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end, handled, sent, results = "timeout", time.time() + timeout + 3, set(), 0, []
    try:
        while time.time() < end and proc.poll() is None:
            time.sleep(0.1)
            body = read(console)
            if any(k in body for k in FATAL):
                reason = "fatal"
                break
            if "OGDONE" in body:
                reason = "done"
                time.sleep(1.5)
                break
            for line in body.splitlines():
                if line.startswith("OGSHOT ") and line not in handled:
                    handled.add(line)
                    with open(inbox, "a") as f:
                        f.write(f"s{sent} con screenshot \"{runs / (line.split()[1] + '.png')}\"\n")
                    sent += 1
                if line.startswith("OGREST ") and line not in handled:
                    handled.add(line)
                    want = line.split()[1] == "near"
                    uz_at, df_at = len(read(uz_log)), len(read(df_log))
                    with open(inbox, "a") as f:
                        f.write(f"r{sent} con netevent df_rest\n")
                    sent += 1
                    count = wait_for(uz_log, r"rest: (\d+) hostile monsters near \((\d+) see the player\)([^\n]*)", 8, uz_at, proc)
                    asked = wait_for(df_log, r"rest: Doom asks to rest, monsters near (\w+)", 8, df_at, proc)
                    refused = bool(asked) and asked.group(1) == "True"
                    ok = bool(count and asked) and refused == want
                    results.append(ok)
                    print("CASE", "pass" if ok else "FAIL", f"rest {line.split()[1]}: Doom {count.group(0) if count else None}; Daggerfall monsters near {asked.group(1) if asked else None}")
                    time.sleep(1.0)
                    with open(inbox, "a") as f:
                        f.write(f"c{sent} con netevent df_rest\n")  # a second press closes Daggerfall's window
                    sent += 1
                    with open(inbox, "a") as f:
                        f.write(f"n{sent} con netevent og_next\n")
                    sent += 1
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    print("stopped:", reason)
    for line in read(console).splitlines():
        if line.startswith("OG") or any(k in line for k in FATAL):
            print(line[:220])
    for line in read(uz_log).splitlines():
        if "DDGUARD" in line or "DDCORPSE" in line:
            print("UZ", line[:220])
    for line in read(df_log).splitlines():
        if "ogtest" in line or "guards:" in line or "corpse" in line or "town: " in line or "exception" in line.lower():
            print("DF", line[:220])
    print("RESULT rest cases", sum(results), "of", len(results), "passed")


def check():
    tc.check()


if __name__ == "__main__":
    argv = sys.argv
    command = argv[1] if len(argv) > 1 else ""
    if command == "assemble" and len(argv) > 2:
        assemble(Path(argv[2]))
    elif command == "run" and len(argv) > 3:
        run(argv[2], argv[3])
    elif command == "check":
        check()
    else:
        sys.exit(__doc__)
