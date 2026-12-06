"""Magic 1 (casting and self spells) in a paired run with both real games on quiet_run's private desktop.

usage: magic.py assemble | run | check
run: starts outside Privateer's Hold with DRLA. Daggerfall's -dfmagictest gives the player six caster-only test spells
  (Heal Health, Fortify Strength, Levitate, True Invisibility, Light, Shield), full magicka and half health, and before
  each cast sets Daggerfall's last spell to the next one. Doom sends the cast key ("netevent df_cast", the command the key
  is bound to) and a 2-point hit (DoomerfallMagicTest.zs, on with +set dd_magictest 1) every 4 s from startup, and logs its
  mirrored state each second (+set dd_magictest 1). Then a Cast When Used ring is used. Checks: each spell released from
  the cast key with magicka spent and its school's uses tallied, its effect on in Daggerfall and mirrored in Doom, and
  Shield absorbing Doom's hits with the pool on the sheet.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, plus the new events doing nothing there, and -norun.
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

REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\magic"))
SOURCE = Path(os.environ.get("DD_SOURCE", r"D:\dev\DoomDaggerfall-loop\review\runtime-dungeons"))  # Data, converter, item and sprite packages.
BUILD = Path(os.environ.get("DD_BUILD", r"D:\dev\DoomDaggerfall-build"))
UZ_BUILD = Path(os.environ["DD_UZ_BUILD"]) if "DD_UZ_BUILD" in os.environ else BUILD / "uzdoom-quiet" / "Release"
SOUND = BUILD / "uzdoom-launcher" / "Release"
BRIDGE_DLL = Path(os.environ["DD_BRIDGE_DLL"]) if "DD_BRIDGE_DLL" in os.environ else BUILD / "bridge-quiet" / "Release" / "doomerfall_bridge.dll"
LAUNCHER = Path(os.environ["DD_LAUNCHER"]) if "DD_LAUNCHER" in os.environ else BUILD / "launcher-quiet" / "Release" / "doomerfall-launcher.exe"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
KEYS = ["Heal-Health", "Fortify-Strength", "Levitate", "Invisibility-True", "Light", "Shield"]


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", UZ_BUILD), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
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
             "--uzdoom-arg +bind --uzdoom-arg p --uzdoom-arg \"netevent df_character\" --uzdoom-arg +bind --uzdoom-arg i --uzdoom-arg \"netevent df_inventory\" "
             "--uzdoom-arg +bind --uzdoom-arg z --uzdoom-arg \"netevent df_rest\"")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Magic 1. Starts outside Privateer's Hold with DRLA. A second after the game starts, a test hook gives you a spellbook\r\n"
        "rem with six test spells cast on yourself (Heal, Fortify Strength, Levitate, True Invisibility, Light, Shield), full magicka and half health. Press Backspace for the spellbook and double click\r\n"
        "rem a spell: Daggerfall casts it. Press X to cast your last spell again. Try Levitate (fly; jump and crouch go up and down),\r\n"
        "rem Invisibility (monsters lose you), Light (needs dynamic lights on), Shield (its pool shows above the health numbers).\r\n"
        "rem Rebind the keys in Options, Customize Controls, Doomerfall Controls.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
        "set BINDS=\r\n"
        f"if not exist \"%HERE%play\\uzdoom.ini\" set BINDS={binds}\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" --iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {mods} {data} "
        "--mod \"%HERE%dfitems.pk3\" --mod \"%HERE%doomerfall.pk3\" --mod \"%HERE%doomerfall-drla.pk3\" --uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
        "--uzdoom-arg -config --uzdoom-arg \"%HERE%play\\uzdoom.ini\" --uzdoom-arg -savedir --uzdoom-arg \"%HERE%play\\saves\" --uzdoom-arg -dfbridgelog --uzdoom-arg \"%HERE%play\\uz.log\" "
        "--uzdoom-arg -ddtowncache --uzdoom-arg \"%HERE%data\\cache\" --uzdoom-arg -ddconverter --uzdoom-arg \"%HERE%data\\converter\\DungeonConverter.exe\" "
        f"--uzdoom-arg -ddarena2 --uzdoom-arg \"{dagger}\\ARENA2\" --uzdoom-arg -skill --uzdoom-arg 3 --uzdoom-arg +map --uzdoom-arg DDT{GROUP:05d} --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 --uzdoom-arg +i_pauseinbackground --uzdoom-arg 0 "
        f"--dfu-arg -dfbridgelog --dfu-arg \"%HERE%play\\df.log\" --dfu-arg -dfsynctest --dfu-arg \"{dagger}\" --dfu-arg -dfmagictest --dfu-arg \"%HERE%play\\magic.log\" --dfu-arg demo "
        "--dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800 %BINDS%\r\n",
        newline="")


def run():
    d = REVIEW / "run"
    d.mkdir(parents=True, exist_ok=True)
    uz_log, df_log, console, launcher, views = d / "uz.log", d / "df.log", d / "log-magic.txt", d / "launcher.log", d / "magic.log"
    for p in (uz_log, df_log, console, launcher, views):
        p.unlink(missing_ok=True)
    uz = ["-noactivate", "-config", str(d / "uz.ini"), "-savedir", str(d / "saves"), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", "magic", "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}", "+exec", str(d / "magic.cfg")]
    (d / "magic.cfg").write_text('set dd_magictest 1\n')  # DoomerfallMagicTest.zs then casts and hurts every 4 s
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfmagictest", str(views), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    command = [sys.executable, QUIET, "--timeout", "200", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(d), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 190
    try:
        while time.time() < end and proc.poll() is None:
            if "ring later" in read(views) or any(k in read(console) for k in FATAL):
                time.sleep(3)
                break
            time.sleep(1)
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    report(views, df_log, console)


def report(views, df_log, console):
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    v, c = read(views), read(console)
    prep = re.search(r"prepared: spells (\d+) magicka (\d+)/(\d+) hp (\d+)/(\d+) str (\d+)", v)
    case(prep, f"the test prepared the player ({prep and prep.group(0)})")
    rel = re.findall(r"released (\d) '([^']*)': magicka (\d+)/\d+ uses (\w+) (\d+) hp (\d+)/(\d+) str (\d+) levitate (\w+) invisible (\w+) light (\w+) shield (\w+)", v)
    armed = {int(i): int(m) for i, _, m in re.findall(r"armed (\d) (\S+), magicka (\d+)", v)}
    keyed = len(re.findall(r"magic: cast key readied Test", read(df_log)))
    case(len(rel) == 6 and keyed >= 6, f"all six spells released from the cast key ({len(rel)} released, {keyed} cast key readies)")
    uses_before = {}
    for i, name, mag, school, uses, hp, hpmax, st, lev, inv, light, shield in rel:
        i = int(i)
        spent = armed.get(i, 0) - int(mag)
        ok = spent > 0 and int(uses) > uses_before.get(school, 0)
        if i == 1:  # Fortify shows on the next magic round, so read Strength at the next release
            later = [int(r[7]) for r in rel if int(r[0]) > 1]
            st = later[0] if later else st
            ok = ok and prep and int(st) > int(prep.group(6))
        uses_before[school] = int(uses)
        detail = {0: f"hp {hp}/{hpmax}", 1: f"str {st} (was {prep and prep.group(6)})", 2: f"levitate {lev}", 3: f"invisible {inv}", 4: f"light {light}", 5: f"shield {shield}"}[i]
        case(ok, f"{name}: magicka spent {spent}, {school} uses {uses}, {detail}")
    # Effects need a magic round to show on the sheet; Doom's per-second state lines show what it mirrored.
    lines = re.findall(r"DFMAGICTEST hp (\d+) fly (\d) nograv (\d) shadow (\d) nevertarget (\d) speed ([\d.]+) jumpz ([\d.]+) shield (-?\d+)/(-?\d+) flags (-?\d+)", c)
    case(any(f == "1" and float(s) != 1.0 for _, f, _, _, _, s, *_ in lines), f"Doom flies while levitating, at Daggerfall's speed share ({sorted({(l[1], l[5]) for l in lines})[:4]})")
    case(any(nt == "1" and sh == "1" for _, _, _, sh, nt, *_ in lines), "True Invisibility: Doom's shadow and never-target flags on")
    case(any(int(fl) >= 0 and int(fl) & 0x10 for *_, fl in lines) and "DFMAGIC light attached DoomerfallSpellLight" in c, "Light flag on the sheet and Doom attaches its light")
    shielded = [(int(hp), int(left)) for hp, *_, left, mx, fl in lines if int(left) > 0]
    falls = len(shielded) > 1 and shielded[-1][1] < shielded[0][1]
    hp_steady = len({hp for hp, _ in shielded[2:-1]}) <= 2 if len(shielded) > 4 else False
    case(falls and hp_steady, f"Shield absorbs Doom's hits: pool {shielded[:1]} -> {shielded[-1:]} while hp holds ({len(shielded)} samples)")
    # A direct health assignment while Shield is up is a loss, not a hit: Daggerfall sets it past Shield.
    loss = re.search(r"hp: applied event \d+: loss 5, hp (\d+) -> (\d+)", read(df_log))
    case("DFMAGICTEST assign health" in c and loss and int(loss.group(1)) - int(loss.group(2)) == 5,
         f"a script's health assignment under Shield is not absorbed ({loss and loss.group(0)})")
    ring = re.search(r"ring: classic spell (-?\d+), hp (\d+) -> (\d+).*\n.*ring later: hp (\d+)", v)
    case(ring and int(ring.group(1)) >= 0 and int(ring.group(4)) > int(ring.group(2)), f"Cast When Used ring heals ({ring and ring.group(0)})")
    for line in c.splitlines():
        if "Script error" in line or any(k in line for k in FATAL):
            print("uz", line[:200])
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds), kinds[:6])
    print(f"RESULT magic: {sum(results)} passed, {len(results) - sum(results)} failed")


def check():
    runs = REVIEW / "run-check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "60" if mods else "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(runs / f"check-{label}.ini"),
                   "-nosound", "-noautoload", "-skill", "3", "-file", *mods, str(REVIEW / "doomerfall.pk3"), *([str(REVIEW / "doomerfall-drla.pk3")] if mods else []),
                   "+logfile", f"check-{label}", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                   "+map", "E1M1", "+wait 35;netevent df_cast;netevent dfm_hit;wait 70;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "exit", code, "| lines", len(body.splitlines()), "| E1M1", "E1M1" in body, "| bridge lines", sum("bridge" in l.lower() for l in body.splitlines()),
              "| magic lines", sum("magic" in l.lower() for l in body.splitlines()),
              "| script errors", sum("Script error" in l for l in body.splitlines()), "| fatal", sum(any(k in l for k in FATAL) for l in body.splitlines()))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-file", str(REVIEW / "doomerfall.pk3"), "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run", "check", "report"))
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "check":
    check()
elif args.command == "report":
    report(REVIEW / "run" / "magic.log", REVIEW / "run" / "df.log", REVIEW / "run" / "log-magic.txt")
else:
    run()
