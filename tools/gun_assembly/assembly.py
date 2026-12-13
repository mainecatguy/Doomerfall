"""Paired test and demo: a DRLA assembly keeps the gun's Daggerfall material (goal bugfix b9).

usage: assembly.py assemble | run | load | check

assemble  builds review/bugfixb9-assembly from the staged build (review/batch41-stage: launcher, data) with this
          checkout's UZDoom, bridge and Daggerfall Unity builds and Doomerfall PK3s, and writes play.bat.
run       both real games on a private desktop in city 9183. Daggerfall's -dfassemblytest gives a Dwarven pistol (hotkey
          7) and an Iron shotgun (hotkey 6); harness.zs draws the pistol, runs DRLA's Silenced Pistol assembly on it,
          swaps to the shotgun and back, and autosaves.
load      fresh copies of both games load that autosave and log what they hold.
check     reads both runs' logs and prints PASS or FAIL for each requirement.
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
sys.path.insert(0, str(REPO / "tools" / "weapon_mods"))
argv, sys.argv = sys.argv, sys.argv[:1]
import paired_buy as base  # noqa: E402  (its staging helpers)
sys.argv = argv

base.REVIEW = REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\bugfixb9-assembly")
base.STAGE = STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch41-stage")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
UZ_BUILT = BUILD / "uzdoom-bugfixb" / "Release"
BRIDGE_BUILT = BUILD / "bridge-bugfixb" / "Release" / "doomerfall_bridge.dll"
LAUNCHER_BUILT = BUILD / "launcher-bugfixb" / "Release" / "doomerfall-launcher.exe"


def assemble():
    base.assemble()
    for name in ("uzdoom.exe", "uzdoom.pk3", "game_support.pk3", "brightmaps.pk3", "lights.pk3", "game_widescreen_gfx.pk3"):
        shutil.copy2(UZ_BUILT / name, REVIEW / "uzdoom" / name)
    shutil.copy2(BRIDGE_BUILT, REVIEW / "dfu" / base.BRIDGE)
    shutil.copy2(BRIDGE_BUILT, REVIEW / "uzdoom" / "doomerfall_bridge.dll")
    shutil.copy2(LAUNCHER_BUILT, REVIEW / "doomerfall-launcher.exe")  # the bridge schema changed: one build for all
    bat = (REVIEW / "play.bat").read_text().splitlines()
    rem = ["rem bugfix b9: a DRLA assembly keeps the gun's Daggerfall material.",
           "rem You start in a city as a test character. After a few seconds you get a Dwarven Pistol on hotkey 7 and a shotgun on 6.",
           "rem Press 7 to draw the pistol, then assemble it the DRLA way (for example a Silenced Pistol: fit the mod packs it needs).",
           "rem Open the inventory: there is one assembled gun, still Dwarven, and no pistol. Press 6 then 7: it comes back Dwarven."]
    lines = [bat[0]] + rem + [l for l in bat[1:] if not l.startswith("rem ")]
    lines = [l.replace("--dfu-arg -dfsynctest", "--dfu-arg -dfassemblytest --dfu-arg demo --dfu-arg -dfsynctest") for l in lines]
    (REVIEW / "play.bat").write_text("\r\n".join(lines) + "\r\n", newline="")
    print("assembled", REVIEW)


def run(mode):
    data, runs = REVIEW / "data", REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    if mode == "run":
        for old in saves.rglob("*auto*.zds"):
            old.unlink()
    autosaves = sorted(saves.rglob("*auto*.zds"), key=lambda f: f.stat().st_mtime)
    if mode == "load" and not autosaves:
        raise SystemExit("no save to load (run first)")
    uz_log, df_log, console, launcher = runs / f"{mode}-uz.log", runs / f"{mode}-df.log", runs / f"log-{mode}.txt", runs / f"{mode}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    harness = runs / "ga_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "GAHarness" }\n')
        z.writestr("cvarinfo.txt", "server nosave int ga_mode = 0;\n")
    uz = ["-noactivate", "-config", str(runs / f"{mode}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(base.GAME / "DAGGER" / "ARENA2"),
          "+logfile", mode, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{base.GROUP:05d}"]
    if mode == "load":
        uz += ["-dfloadtest", f"resume:{autosaves[-1]}", "+ga_mode", "2"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(base.GAME / "DAGGER"), "-dfassemblytest"] + (["keep"] if mode == "load" else []) + ["-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    timeout = 120 if mode == "load" else 150
    command = [sys.executable, base.QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(base.GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in base.mods() + [harness]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = base.read(console)
        if "GASM done" in body:
            reason = "done"
            time.sleep(3)
            break
        if any(k in body for k in base.FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    for line in base.read(console).splitlines():
        if "GASM" in line or "Script error" in line or any(k in line for k in base.FATAL):
            print(line[:260])
    for line in base.read(df_log).splitlines():
        if "assemblytest" in line or "assembled" in line or "unexpected gun" in line or "put away" in line:
            print("df", line[:260])


def check():
    runs = REVIEW / "run"
    con, df = base.read(runs / "log-run.txt"), base.read(runs / "run-df.log")
    lcon, ldf = base.read(runs / "log-load.txt"), base.read(runs / "load-df.log")
    results = []

    def need(name, ok):
        results.append(ok)
        print("PASS" if ok else "FAIL", name)

    def note(body, what):
        m = re.search(r"GASM " + re.escape(what) + r": ready (\S+), guns([^,]*), material token (-?\d+)", body)
        return (m.group(1), m.group(2).split(), int(m.group(3))) if m else None

    drawn, after, back, loaded = note(con, "pistol drawn, assembling"), note(con, "after assembly, pressing 6"), note(con, "assembled gun drawn again"), note(lcon, "after load")
    need("Doom: the Dwarven pistol is drawn with material token 5", drawn == ("RLPistol", ["RLPistol"], 5))
    need("Doom: after the assembly it holds only the Silenced Pistol, material token still 5", after == ("RLSilencedPistol", ["RLSilencedPistol"], 5))
    need("Doom: drawn again after the shotgun, the Silenced Pistol has material token 5", back == ("RLSilencedPistol", ["RLSilencedPistol"], 5))
    need("Doom: after load it holds the Silenced Pistol with material token 5", loaded == ("RLSilencedPistol", ["RLSilencedPistol"], 5))

    def guns(body):
        lines = re.findall(r"assemblytest: guns (.*)", body)
        return lines[-1] if lines else ""

    def entries(line):
        return re.findall(r"\[(\S+) (\S+) uid (\d+)( held)?\]", line)

    gave = re.search(r"assemblytest: gave .*\(uid (\d+)\)", df)
    uid = gave.group(1) if gave else None
    need("Daggerfall: told of the assembly", re.search(r"assembled: \"RLPistolPickup\" is now \"RLSilencedPistolPickup\".*material Dwarven", df) is not None)
    need("Daggerfall: no gun was dropped as unexpected", "unexpected gun" not in df and "unexpected gun" not in ldf)
    # The character also owns its own starter pistol (another uid); only the given pistol may change.
    before_lines = re.findall(r"assemblytest: guns (.*)", df[:df.find("hotkeys: assembled:")]) if "hotkeys: assembled:" in df else []
    before = entries(before_lines[-1]) if before_lines else []
    need(f"Daggerfall before the assembly: the given pistol (uid {uid}) is a held Dwarven RLPistolPickup",
         any(x[2] == uid and x[0] == "RLPistolPickup" and x[1] == "Dwarven" and x[3] for x in before))
    for label, body in (("after the run", df), ("after load", ldf)):
        e = entries(guns(body))
        mine = [x for x in e if x[2] == uid]
        others_before = sorted((x[0], x[1], x[2]) for x in before if x[2] != uid)
        others_now = sorted((x[0], x[1], x[2]) for x in e if x[2] != uid)
        need(f"Daggerfall {label}: uid {uid} is now one held Dwarven Silenced Pistol; every other gun item as before (no duplicate, none lost)",
             len(mine) == 1 and mine[0][0] == "RLSilencedPistolPickup" and mine[0][1] == "Dwarven" and mine[0][3] == " held"
             and len(e) == len(before) and others_now == others_before)
    need("Daggerfall: the shotgun was put away and the Silenced Pistol drawn back", re.search(r"put away \"Shotgun\"", df) is not None)
    print("ALL PASS" if all(results) else "SOME FAILED")


if sys.argv[1:2] == ["assemble"]:
    assemble()
elif sys.argv[1:2] in (["run"], ["load"]):
    run(sys.argv[1])
elif sys.argv[1:2] == ["check"]:
    check()
else:
    print(__doc__)
