"""Paired test and demo for using a DRLA mod pack in one step (card modpackuse 01).

usage: hotkey_use.py assemble | run | load

assemble  builds review/modpackuse from the staged build (review/batch19-stage: launcher, bridge, data), this checkout's
          UZDoom and Daggerfall Unity builds and Doomerfall PK3s, and writes play.bat.
run       both real games on a private desktop in city 9183. Daggerfall's -dfmodpacktest puts Power Modpacks on hotkey 9;
          hotkey_harness.zs presses the hotkeys (fist, pistol to its limit, a gun that takes no basic mods), checks a
          pack already waiting in Doom's inventory, uses one from the inventory window, tries the other packs and autosaves.
load      fresh copies of both games load that autosave and log the guns' mods.
"""
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
argv, sys.argv = sys.argv, sys.argv[:1]
import paired_buy as base  # noqa: E402  (its staging helpers; prints its usage on import)
sys.argv = argv

base.REVIEW = REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\modpackuse")
base.STAGE = STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch19-stage")
BUILT = REPO.parent / "DoomDaggerfall-build" / "uzdoom"


def assemble():
    base.assemble()
    for name in ("uzdoom.exe", "uzdoom.pk3", "game_support.pk3", "brightmaps.pk3", "lights.pk3", "game_widescreen_gfx.pk3"):
        source = BUILT / "Release" / name
        if not source.exists():
            source = BUILT / name
        shutil.copy2(source, REVIEW / "uzdoom" / name)
    door = base.building_door("WeaponSmith")
    start = f"""version "4.14"
// Demo only: starts a few steps from a weaponsmith's door with Power Modpacks waiting in nothing but Daggerfall.
class MPDemoStart : StaticEventHandler
{{
	bool done;
	override void WorldLoaded(WorldEvent e) {{ if (e.IsSaveGame) done = true; }}
	override void WorldTick()
	{{
		if (done || level.maptime < 5 || !players[0].mo) return;
		done = true;
		let p = players[0].mo;
		p.SetOrigin(({door[3]} + {door[6]} * 160, {door[4]} + {door[7]} * 160, {door[5]}), false);
		p.angle = atan2(-({door[7]}), -({door[6]}));
	}}
}}
"""
    with zipfile.ZipFile(REVIEW / "demo_start.pk3", "w") as z:
        z.writestr("zscript.txt", start)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "MPDemoStart" }\n')
    bat = (REVIEW / "play.bat").read_text().splitlines()
    rem = ["rem modpackuse 01: using a DRLA weapon mod pack (hotkey or inventory) fits it to the gun in hand at once.",
           "rem You start in a city as a test character who is given 8 Power Modpacks after a few seconds, on hotkey 9.",
           "rem With the pistol in your hands press 9: one is fitted at once. Press 9 until it takes no more. Press 1 (fist) then 9.",
           "rem 3 draws a shotgun to try another gun.",
           "rem I opens the inventory: Use a pack there too. Pick up or buy another gun to try it."]
    lines = [bat[0]] + rem + [l for l in bat[1:] if not l.startswith("rem ")]
    lines = [l.replace("--dfu-arg -dfsynctest", "--dfu-arg -dfmodpacktest --dfu-arg demo --dfu-arg -dfsynctest") for l in lines]
    (REVIEW / "play.bat").write_text("\r\n".join(lines) + "\r\n", newline="")
    print("assembled", REVIEW)


def run(mode):
    data, runs = REVIEW / "data", REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    if mode == "run":   # keep only this run's autosave
        for old in saves.rglob("*auto*.zds"):
            old.unlink()
    autosaves = sorted(saves.rglob("*auto*.zds"), key=lambda f: f.stat().st_mtime)
    if mode == "load" and not autosaves:
        raise SystemExit("no save to load (run first)")
    uz_log, df_log, console, launcher = runs / f"{mode}-uz.log", runs / f"{mode}-df.log", runs / f"log-{mode}.txt", runs / f"{mode}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    harness = runs / "hk_harness.pk3"   # one name for the save and the load
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "hotkey_harness.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "HKUse" }\n')
        z.writestr("cvarinfo.txt", "server nosave int hk_mode = 0;\n")
    uz = ["-noactivate", "-config", str(runs / f"{mode}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(base.GAME / "DAGGER" / "ARENA2"),
          "+logfile", mode, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{base.GROUP:05d}"]
    if mode == "load":
        uz += ["-dfloadtest", f"resume:{autosaves[-1]}", "+hk_mode", "2"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(base.GAME / "DAGGER"), "-dfmodpacktest"] + (["keep"] if mode == "load" else []) + ["-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    timeout = 120 if mode == "load" else 200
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
        if "HKUSE done" in body:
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
    words = ("HKUSE", "DFMODS use", "doomitems: use", "stays in your", "You fit", "This weapon", "This rifle", "too advanced",
             "Mod again", "cannot use", "load test", "Script error") + base.FATAL
    for line in base.read(console).splitlines():
        if any(w in line for w in words):
            print(line[:260])
    for line in base.read(uz_log).splitlines():
        if "save " in line or "error" in line:
            print("uz", line[:200])
    for line in base.read(df_log).splitlines():
        if "modpacktest" in line or "doomitems: use" in line or "press key" in line or "error" in line:
            print("df", line[:220])
    kinds = sorted({l[:150] for l in base.read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds), kinds[:5])


if sys.argv[1:2] == ["assemble"]:
    assemble()
elif sys.argv[1:2] in (["run"], ["load"]):
    run(sys.argv[1])
else:
    print(__doc__)
