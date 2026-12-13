"""Guard ids from fixed inputs, in paired games (goal: guard and creature ids from the clock).

usage: guard_ids.py assemble        builds review\\guard-ids: town data, dfitems.pk3 and Daggerfall Unity's portable
                                    settings from review\\luck-mix-guards; this checkout's UZDoom
                                    (D:\\dev\\DoomDaggerfall-build\\uzdoom-seedsguard), bridge, launcher, Daggerfall Unity
                                    build and doomerfall pk3s; and the demo play.bat.
       guard_ids.py run <name>      one fresh paired game (town start at noon, DRLA). Daggerfall's -dfguardtest calls the
                                    guards inside the Gothway tavern with the clock set to 12:05 (-dfguardminute 725);
                                    the harness (guard_ids.zs) kills them, autosaves with their corpses kept, the driver
                                    loads that save, Daggerfall calls guards again at 12:05, and the harness kills those.
       guard_ids.py compare         runs fresh1 and fresh2 and checks them against each other.
       guard_ids.py recheck         compare's checks again on the existing fresh1 and fresh2 logs.
       guard_ids.py check           DOOM.WAD E1M1 with no bridge, stock and with DRLA.
Wrap the script in quiet_run.py: it starts the launcher.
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
import town_corpses as tc  # noqa: E402  (launch arguments, tavern door, E1M1 check)

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\guard-ids")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\luck-mix-guards")
DLLS = Path(r"D:\dev\DoomDaggerfall-loop\review\loot-seeds-unscoped\uzdoom")  # soft_oal.dll and sndfile.dll
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
tc.REVIEW = REVIEW
MINUTE = 725  # 12:05
SPAWNED = re.compile(r"DDGUARD spawned ([0-9a-f]{16}) in slot \d+ with (\S+)")
SENT = re.compile(r"guards: sent ([0-9a-f]{16}) \(")
KEPT = re.compile(r"corpse: kept ([0-9a-f]{16}) .*; (\d+) corpses in all")


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data", "dfu"):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
    shutil.copytree(SOURCE / "data", REVIEW / "data")
    shutil.copytree(BUILD / "uzdoom-seedsguard" / "Release", REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ilk", "*.lib", "*.exp", "*.ini"))
    for dll in ("soft_oal.dll", "sndfile.dll"):
        shutil.copy2(DLLS / dll, REVIEW / "uzdoom" / dll)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("Player*.log", "*.pdb"))
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    shutil.copy2(BUILD / "launcher-seedsguard" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / "bridge-seedsguard" / "Release" / "doomerfall_bridge.dll", plugins)
    shutil.copy2(SOURCE / "dfu" / "Portable.txt", REVIEW / "dfu")
    shutil.copytree(SOURCE / "dfu" / "PortableAppdata", REVIEW / "dfu" / "PortableAppdata", dirs_exist_ok=True)
    build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.check_call([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    note = [
        "rem Guard ids from place and game time (no clock). Town start with DRLA at noon, 1280x800 window.",
        "rem Test only: -dfguardtest calls the guards as soon as you walk into a shop, tavern or house, with the clock set",
        "rem to 12:05 (-dfguardminute 725). Note each guard's weapon. Quit, start again, walk into the same place: the same",
        "rem guards carry the same weapons. Kill them, save, load: the guards called again carry weapons of their own and",
        "rem the kept corpses stay where they fell.",
    ]
    play = REVIEW / "play"
    command = tc.launch_args(play, tc.size_args(1280, 800) + ["+i_pauseinbackground", "0"],
                             ["-dfmute", "-dftownhour", "12", "-dfguardtest", "-dfguardminute", str(MINUTE)], False)
    line = " ".join(f'"{a}"' if " " in a or "\\" in a else a for a in command).replace(str(REVIEW) + "\\", "%HERE%")
    (REVIEW / "play.bat").write_text("@echo off\r\n" + "\r\n".join(note) + "\r\n"
                                     "set \"HERE=%~dp0\"\r\nif not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
                                     f"start \"\" {line}\r\n", newline="")


def run(name):
    """One fresh paired game; returns a dict of what each pass showed."""
    runs = REVIEW / "run" / name
    shutil.rmtree(runs, ignore_errors=True)
    (runs / "qa").mkdir(parents=True)
    (runs / "saves").mkdir()
    inbox = runs / "qa" / "inbox.txt"
    inbox.write_text("")
    harness = runs / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "guard_ids.zs").read_text().replace("@DOOR@", ", ".join(tc.tavern_door()[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "GIHarness" }\n')
    console = runs / "log-console.txt"
    uz = ["-ddqa", str(inbox.parent), "-noactivate", "-nosound", "-noautoload", "-file", str(harness), "+logfile", "console", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+dd_debugmessages", "0"] + tc.size_args(1280, 800)
    df = ["-dfmute", "-dftownhour", "12", "-dfguardtest", "-dfguardminute", str(MINUTE)]
    proc = subprocess.Popen(tc.launch_args(runs, uz, df, True), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end, loaded = "timeout", time.time() + 480, False
    try:
        while time.time() < end and proc.poll() is None:
            time.sleep(0.5)
            body = tc.read(console)
            if any(k in body for k in tc.FATAL):
                reason = "fatal"
                break
            if "GISAVED" in body and not loaded:
                time.sleep(3)  # let the paired save finish writing
                newest = max((runs / "saves").glob("auto*.zds"), key=lambda p: p.stat().st_mtime, default=None)
                if newest is None:
                    reason = "no autosave"
                    break
                loaded = True
                with open(inbox, "a") as f:
                    f.write(f"s0 con load {newest.name}\n")
            if "GIDONE" in body:
                reason = "done"
                time.sleep(2)
                break
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    return parse(name, reason)


def parse(name, reason="done"):
    """What a run's logs show; reason is how the launch ended (parse alone assumes it ended normally)."""
    runs = REVIEW / "run" / name
    body = tc.read(runs / "log-console.txt")
    uzl = tc.read(runs / "uz.log")
    dfl = tc.read(runs / "df.log")
    for line in body.splitlines():
        if line.startswith("GI") or "DDGUARD spawned" in line or any(k in line for k in tc.FATAL):
            print(line[:200])
    # Split both logs at the load.
    cut = body.find("GILOADED")
    dcut = dfl.find("guardtest: a save loaded")
    spawned_text = body + uzl  # DD_DebugPrintf may reach either
    first_df, second_df = (dfl[:dcut], dfl[dcut:]) if dcut >= 0 else (dfl, "")
    result = {
        "reason": reason,
        "loaded": cut >= 0 and dcut >= 0,
        "sent": [SENT.findall(first_df), SENT.findall(second_df)],
        "kept": [KEPT.findall(first_df), KEPT.findall(second_df)],
        "taken": len(re.findall(r"guards: id \S+ is taken", second_df)),
        "notkept": len(re.findall(r"not kept \(no location, not inside, or already kept\)", dfl)),
        "restored": re.findall(r"town: ledger restored with \d+ deaths and (\d+) corpses", dfl),
        "listed": (re.findall(r"town: at home in building .*", second_df) or [""])[-1],
        "clock": re.findall(r"guardtest: clock set to (.*)", dfl),
        "spawned": SPAWNED.findall(spawned_text),
        "kills": len(re.findall(r"^GIKILL ", body, re.M)),
    }
    print(name, result)
    return result


def judge(label, r):
    s1, s2 = r["sent"]
    k1 = [i for i, _ in r["kept"][0]]
    weapons = dict(r["spawned"])
    checks = [
        (f"{label}: run ended normally after a load", r["reason"] == "done" and r["loaded"]),
        (f"{label}: guards called before and after the load ({len(s1)}, {len(s2)})", len(s1) > 0 and len(s2) > 0),
        (f"{label}: every call was at 12:05", len(r["clock"]) >= 2 and all("12:05" in c for c in r["clock"])),
        (f"{label}: corpses of the first call kept ({len(k1)})", len(k1) > 0),
        (f"{label}: the load restored them ({r['restored']})", r["restored"] and int(r["restored"][-1]) >= len(k1)),
        (f"{label}: after the load, Daggerfall still lists the first call's corpses to Doom", k1 and all(i in r["listed"] for i in k1)),
        (f"{label}: no guard after the load has a kept corpse's or an earlier guard's id", not (set(s2) & set(s1)) and not (set(s2) & set(k1))),
        (f"{label}: taken ids were skipped ({r['taken']})", r["taken"] > 0),
        (f"{label}: no ids repeat inside a pass", len(set(s1)) == len(s1) and len(set(s2)) == len(s2)),
        (f"{label}: the second call's guards left corpses of their own", len(r["kept"][1]) > 0 and all(i not in k1 for i, _ in r["kept"][1])),
        (f"{label}: no corpse was refused as already kept ({r['notkept']})", r["notkept"] == 0),
        (f"{label}: Doom spawned every sent guard with a weapon", all(i in weapons for i in s1 + s2)),
    ]
    return checks


def prefix(x, y):
    n = min(len(x), len(y))
    return n > 0 and x[:n] == y[:n]


def compare(again=False):
    a, b = (parse("fresh1"), parse("fresh2")) if again else (run("fresh1"), run("fresh2"))
    checks = judge("fresh1", a) + judge("fresh2", b)
    wa, wb = dict(a["spawned"]), dict(b["spawned"])
    print("fresh1 ids/weapons", [(i, wa.get(i)) for i in a["sent"][0] + a["sent"][1]])
    print("fresh2 ids/weapons", [(i, wb.get(i)) for i in b["sent"][0] + b["sent"][1]])
    checks += [
        # How many guards one call brings is Daggerfall's own live roll (PlayerEntity.SpawnCityGuards, 2 to 5; a crime
        # reaction the seed audit leaves live), so runs may call different numbers. The ids are one fixed sequence for
        # this place and minute (a load skips the ids its corpses hold), so one run's ids must start the other's.
        ("two fresh runs: the guard ids, both calls in order, are one sequence (one run's start the other's)",
         prefix(a["sent"][0] + a["sent"][1], b["sent"][0] + b["sent"][1])),
        ("two fresh runs: the first call starts with the same ids", prefix(a["sent"][0], b["sent"][0])),
        ("two fresh runs: each guard id carries the same weapon in Doom",
         all(wa.get(i) == wb.get(i) and wa.get(i) for i in a["sent"][0] + a["sent"][1] if i in b["sent"][0] + b["sent"][1])),
    ]
    out = REVIEW / "run" / "summary.txt"
    with open(out, "w") as f:
        for label, ok in checks:
            line = ("PASS " if ok else "FAIL ") + label
            print(line)
            f.write(line + "\n")
        verdict = "RESULT " + ("PASS" if all(ok for _, ok in checks) else "FAIL")
        print(verdict)
        f.write(verdict + "\n")


if __name__ == "__main__":
    argv = sys.argv
    command = argv[1] if len(argv) > 1 else ""
    if command == "assemble":
        assemble()
    elif command == "run" and len(argv) > 2:
        judge_checks = judge(argv[2], run(argv[2]))
        for label, ok in judge_checks:
            print("PASS" if ok else "FAIL", label)
    elif command == "compare":
        compare()
    elif command == "recheck":  # compare's checks on the logs of the last compare, without launching
        compare(True)
    elif command == "playbat":
        write_demo()
    elif command == "check":
        tc.check()
    else:
        sys.exit(__doc__)
