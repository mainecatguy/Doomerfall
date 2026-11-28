"""Paired test and demo for DRLA weapon mod packs (card weaponmods 01): buy one at a weaponsmith, apply it to a gun.

usage: paired_buy.py assemble | run [NAME] [--lots] | save | load

assemble  builds review/weapon-mods from the staged integration build (review/batch17-stage: UZDoom, launcher, bridge,
          dungeon data) plus this checkout's Daggerfall Unity build and Doomerfall PK3s, and writes play.bat.
run       walks into the weaponsmith of city 9183 with both real games on a private desktop (tools/shop_menu/harness.zs).
          Daggerfall's -dfshoptest -dfshopmod hook buys a Power Modpack from the first shelf (putting one there if the
          shop stocked none), logs its value (600) and shop price, and Uses it from the inventory, which hands it to Doom.
          tools/weapon_mods/apply_harness.zs then uses the pack twice in Doom (DRLA's own way to fit it to the gun in hand)
          and logs the gun's mod tokens.
save      the same buy and Use, but tools/weapon_mods/save_harness.zs leaves the pack unfitted in Doom's inventory bar and
          asks for an autosave (the bridge's synchronized save). The save is kept in run/saves.
load      fresh copies of both games load that save (Doom's -dfloadtest resume); save_harness.zs then checks the pack is
          still waiting in the inventory bar and fits it to the gun in hand.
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

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\weapon-mods")
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch17-stage")
CITY_CACHE = Path(r"D:\dev\DoomDaggerfall-loop\review\busy-wait\data\cache")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
GROUP = 9183
DUNGEON = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
BRIDGE = Path("DaggerfallUnity_Data") / "Plugins" / "x86_64" / "doomerfall_bridge.dll"


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "dfu"):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
    shutil.copytree(STAGE / "uzdoom", REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.ini"))
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    (REVIEW / "dfu" / BRIDGE).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(STAGE / "dfu" / BRIDGE, REVIEW / "dfu" / BRIDGE)
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    data = REVIEW / "data"
    (data / "cache").mkdir(parents=True, exist_ok=True)
    for name in DUNGEON:
        shutil.copy2(STAGE / "data" / name, data / name)
    if not (data / "converter").exists():
        shutil.copytree(STAGE / "data" / "converter", data / "converter")
    shutil.copy(CITY_CACHE / f"T{GROUP:05d}.ddt", data / "cache" / f"T{GROUP:05d}.ddt")
    for name in ("doomerfall-launcher.exe", "dfitems.pk3"):
        shutil.copy2(STAGE / name, REVIEW / name)
    build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.check_call([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    write_demo()
    print("assembled", REVIEW)


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def building_door(kind, group=GROUP):
    """The first door of a building of this Daggerfall type in the town (as tools/shop_menu does it)."""
    data = REVIEW / "data"
    listed = subprocess.run([str(data / "converter" / "DungeonConverter.exe"), "--group", str(group), "--list-buildings", "--arena2", str(GAME / "DAGGER" / "ARENA2")],
                            stdin=subprocess.DEVNULL, capture_output=True, text=True)
    types = {int(m[0]): m[1] for m in re.findall(r"BUILDING (\d+) (\S+)", listed.stdout)}
    rows = [l.split() for l in lumps(data / "cache" / f"T{group:05d}.ddt")["DDDOORS"].decode().splitlines() if l.startswith("0 ")]
    found = next((r for r in rows if types.get(int(r[1])) == kind), None)
    if not found:
        raise SystemExit(f"no {kind} in town {group}; types here: {sorted(set(types.values()))}")
    return found


def mods():
    return [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DUNGEON] + [REVIEW / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3")]


def write_demo():
    door = building_door("WeaponSmith")
    start = f"""version "4.14"
// Demo only: starts the player a few steps from a weaponsmith's door, facing it, with gold to spend.
class WMDemoStart : StaticEventHandler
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
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "WMDemoStart" }\n')
    modargs = " ".join(f'--mod "{m}"' for m in mods()).replace(str(REVIEW) + "\\", "%HERE%")
    dagger = GAME / "DAGGER"
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem weaponmods 01: DRLA weapon mod packs are Daggerfall items (600 gold basic, 1800 exotic, 0.5 kg), sold by the shops that sell Doom guns,\r\n"
        "rem about 1 per 25 guns (a tinkerer's shop, 1 in 5, sees 4x that). They also drop beside about 1 in 25 guns monsters drop in dungeons.\r\n"
        "rem You start in a city facing its weaponsmith, with DRLA. Shelves rarely hold a mod pack: the test hook puts one there only in the automated test.\r\n"
        "rem To try applying one: take a mod pack from a shelf or a dungeon, open the inventory (I), Use it (it goes to Doom), then use it twice\r\n"
        "rem from Doom's inventory bar (DRLA's mod pack use) with your gun in hand. Info (Q) on a pack shows its rarity.\r\n"
        "rem E is Interact, Q is Info, I opens the inventory, K opens fast travel.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
        "set BINDS=\r\n"
        "if not exist \"%HERE%play\\uzdoom.ini\" set BINDS=--uzdoom-arg +bind --uzdoom-arg q --uzdoom-arg \"netevent df_info\" --uzdoom-arg +bind --uzdoom-arg e --uzdoom-arg \"netevent df_interact\" "
        "--uzdoom-arg +bind --uzdoom-arg i --uzdoom-arg \"netevent df_inventory\" --uzdoom-arg +bind --uzdoom-arg k --uzdoom-arg \"netevent df_fast_travel\"\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" --iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {modargs} "
        "--mod \"%HERE%demo_start.pk3\" --uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
        "--uzdoom-arg -config --uzdoom-arg \"%HERE%play\\uzdoom.ini\" --uzdoom-arg -savedir --uzdoom-arg \"%HERE%play\\saves\" --uzdoom-arg -dfbridgelog --uzdoom-arg \"%HERE%play\\uz.log\" "
        "--uzdoom-arg -ddtowncache --uzdoom-arg \"%HERE%data\\cache\" --uzdoom-arg -ddconverter --uzdoom-arg \"%HERE%data\\converter\\DungeonConverter.exe\" "
        f"--uzdoom-arg -ddarena2 --uzdoom-arg \"{dagger}\\ARENA2\" --uzdoom-arg -skill --uzdoom-arg 3 --uzdoom-arg +map --uzdoom-arg DDT{GROUP:05d} --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 --uzdoom-arg +i_pauseinbackground --uzdoom-arg 0 "
        f"--dfu-arg -dfbridgelog --dfu-arg \"%HERE%play\\df.log\" --dfu-arg -dfsynctest --dfu-arg \"{dagger}\" --dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800 %BINDS%\r\n",
        newline="")


def run(name, mode="apply"):
    data, runs = REVIEW / "data", REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    if mode == "save":   # autosaves are named per character (DD_BridgeSlotName): keep only this run's
        for old in saves.rglob("*auto*.zds"):
            old.unlink()
    autosaves = sorted(saves.rglob("*auto*.zds"), key=lambda f: f.stat().st_mtime)
    autosave = autosaves[-1] if autosaves else saves / "auto00.zds"
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    door = building_door("WeaponSmith")
    print("door", door[:3], "building", door[1])
    text = (REPO / "tools" / "shop_menu" / "harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8]))
    apply = (HERE / ("apply_harness.zs" if mode == "apply" else "save_harness.zs")).read_text().replace('version "4.14"', "")
    harness = runs / ("wmsl_harness.pk3" if mode != "apply" else f"{name}_harness.pk3")   # one name for the save and the load
    with zipfile.ZipFile(harness, "w") as z:
        if mode == "load":   # no walk to the shop: the save puts the player where it was made
            z.writestr("zscript.txt", 'version "4.14"\n' + apply)
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "WMSaveLoad" }\n')
        else:
            z.writestr("zscript.txt", text + "\n" + apply)
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "SMHarness", "%s" }\n' % ("WMApply" if mode == "apply" else "WMSaveLoad"))
        if mode != "apply":
            z.writestr("cvarinfo.txt", "server nosave int wmsl_mode = 0;\n")
    uz = ["-noactivate", "-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
    if mode == "load":
        if not autosave.exists():
            raise SystemExit(f"no save to load: {autosave} (run save first)")
        uz += ["-dfloadtest", f"resume:{autosave}", "+wmsl_mode", "2"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER")] + ([] if mode == "load" else ["-dfshoptest", "-dfshopmod"]) + [ "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    if "--lots" in sys.argv:
        df.append("-dfshoplotstest")
    timeout = 1500 if "--lots" in sys.argv else 120 if mode == "load" else 180
    dfu = REVIEW / "dfu" / "DaggerfallUnity.exe"
    if "--lots" in sys.argv:
        # The long survey runs under its own exe name (a copy, with a junction to the same data folder): other lanes'
        # cleanup kills every "DaggerfallUnity.exe" that has the bridge loaded (taskkill /IM), which ended two surveys.
        dfu = REVIEW / "dfu" / "WMSurveyDFU.exe"
        shutil.copy2(REVIEW / "dfu" / "DaggerfallUnity.exe", dfu)
        if not (REVIEW / "dfu" / "WMSurveyDFU_Data").exists():
            subprocess.check_call(["cmd", "/c", "mklink", "/J", str(REVIEW / "dfu" / "WMSurveyDFU_Data"), str(REVIEW / "dfu" / "DaggerfallUnity_Data")], stdout=subprocess.DEVNULL)
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(dfu), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in mods() + [harness]:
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
        done = mode == "apply" and "WMAPPLY done" in body or mode == "load" and "WMSL done" in body or mode == "save" and "WMSL asking" in body and re.search(r"save \d+: autosave", read(uz_log))
        if done and ("--lots" not in sys.argv or "shoplots: done" in read(df_log)):
            reason = "done"
            time.sleep(1)
            break
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    for line in read(console).splitlines():
        if re.match(r"(ND[A-Z]+|WMAPPLY|WMSL) ", line) or "load test" in line or "doomitems:" in line or any(k in line for k in FATAL):
            print(line[:220])
    for line in read(uz_log).splitlines():
        if re.search(r"save \d+:|load \d+:|error", line):
            print("uz", line[:220])
    if mode == "save":
        made = sorted(saves.rglob("*auto*.zds"))
        print("save file:", made[-1] if made else "MISSING")
    for line in read(df_log).splitlines():
        if re.search(r"shoptest:|weapon mods|doomitems: (use|used|after load)|error", line):
            print("df", line[:320])
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds))
    for line in kinds[:5]:
        print("  ", line)


if sys.argv[1:2] == ["assemble"]:
    assemble()
elif sys.argv[1:2] in (["save"], ["load"]):
    run(sys.argv[1], sys.argv[1])
elif sys.argv[1:2] == ["run"]:
    run(sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "t")
else:
    print(__doc__)
