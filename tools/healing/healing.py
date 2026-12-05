"""Magic 3 (every HP restoration source is 3x) in a paired run with both real games on quiet_run's private desktop.

usage: healing.py assemble | run | check | report
run: starts outside Privateer's Hold with DRLA. Daggerfall's -dfhealtest drinks each healing potion and casts Heal
  Health, Regenerate and Transfer Health on the player, and strikes with a Vampiric sword, each once with the Doomerfall
  scale at 1 (Daggerfall's amount) and once as the session has it, then watches the career Regenerate Health special and
  a Regenerates Health ring tick. Checks: every amount is 3x and max HP does not change.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, and -norun.
"""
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

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\magic-healing")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\runtime-dungeons")  # Data, converter, item and sprite packages.
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
NATIVE = BUILD / "batch34"
UZ_BUILD = NATIVE / "uzdoom" / "Release"
SOUND = BUILD / "uzdoom-launcher" / "Release"
BRIDGE_DLL = NATIVE / "bridge" / "Release" / "doomerfall_bridge.dll"
LAUNCHER = NATIVE / "launcher" / "Release" / "doomerfall-launcher.exe"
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
        if (SOUND / dll).exists():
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


def mod_list():
    return [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]


def write_demo():
    here = lambda p: str(p).replace(str(REVIEW), "%HERE%").replace("%HERE%\\", "%HERE%")
    mods = " ".join(f'--mod "{here(m)}"' for m in mod_list())
    dagger = GAME / "DAGGER"
    uz = ["-config", r"%HERE%play\uzdoom.ini", "-savedir", r"%HERE%play\saves", "-dfbridgelog", r"%HERE%play\uz.log",
          "-ddtowncache", r"%HERE%data\cache", "-ddconverter", r"%HERE%data\converter\DungeonConverter.exe",
          "-ddarena2", str(dagger / "ARENA2"), "-skill", "3", "+map", f"DDT{GROUP:05d}", "+vid_fullscreen", "0", "+i_pauseinbackground", "0"]
    df = ["-dfbridgelog", r"%HERE%play\df.log", "-dfsynctest", str(dagger), "-dfhealtest", r"%HERE%play\heal.log", "demo",
          "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    binds = ["+bind", "x", "netevent df_cast", "+bind", "backspace", "netevent df_spellbook", "+bind", "p", "netevent df_character",
             "+bind", "i", "netevent df_inventory", "+bind", "z", "netevent df_rest"]
    quote = lambda flag, args: " ".join(f'{flag} "{a}"' for a in args)
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Magic 3: every HP restoration source is 3x. Starts outside Privateer's Hold with DRLA. A few seconds after the\r\n"
        "rem game starts, a test hook gives you three of each healing potion and a Heal Health spell (10 points in\r\n"
        "rem Daggerfall, so 30 here), and lowers your health to a fifth. Press I to drink a potion, Backspace for the\r\n"
        "rem spellbook (double click the spell), X to cast it again. P is the character sheet, Z rests.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
        "set BINDS=\r\n"
        f"if not exist \"%HERE%play\\uzdoom.ini\" set BINDS={quote('--uzdoom-arg', binds)}\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" "
        f"--iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {mods} --uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
        f"{quote('--uzdoom-arg', uz)} {quote('--dfu-arg', df)} %BINDS%\r\n",
        newline="")


def run():
    d = REVIEW / "run"
    d.mkdir(parents=True, exist_ok=True)
    uz_log, df_log, console, launcher, heal = d / "uz.log", d / "df.log", d / "log-heal.txt", d / "launcher.log", d / "heal.log"
    for p in (uz_log, df_log, console, launcher, heal):
        p.unlink(missing_ok=True)
    uz = ["-noactivate", "-config", str(d / "uz.ini"), "-savedir", str(d / "saves"), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", "heal", "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfhealtest", str(heal), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    command = [sys.executable, QUIET, "--timeout", "260", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(d), "--log", str(launcher)]
    for mod in mod_list():
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 250
    try:
        while time.time() < end and proc.poll() is None:
            body = read(heal)
            if " done" in body or " error " in body or any(k in read(console) for k in FATAL):
                time.sleep(2)
                break
            time.sleep(1)
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    report()


def report():
    d = REVIEW / "run"
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    v, c = read(d / "heal.log"), read(d / "log-heal.txt")
    prep = re.search(r"prepared: .*session scale (\d+)", v)
    case(prep and prep.group(1) == "3", f"in the bridge session ({prep and prep.group(0)})")
    measures = re.findall(r"measure '(.*)': daggerfall (-?\d+) doomerfall (-?\d+) from (\d+) max (\d+) -> (\d+)", v)
    case(sum(m[0].startswith("potion") for m in measures) >= 3, "the healing potions were found and drunk")
    for name, theirs, ours, start, before, after in measures:
        theirs, ours = int(theirs), int(ours)
        if name.startswith("spell Transfer"):  # Net of 10 damage: Daggerfall 10 - 10, Doomerfall 30 - 10.
            ok = theirs == 0 and ours == 20
        else:
            ok = theirs > 0 and ours == 3 * theirs and int(start) + ours < int(after)  # below max, so not clamped
        case(ok and before == after, f"{name}: Daggerfall {theirs} HP, Doomerfall {ours} HP, max {before} -> {after}")
    ticks = re.findall(r"ticks '(.*)': (\d+) heals of \[([\d,]*)\]", v)
    for name, count, values in ticks:
        got = [int(x) for x in values.split(",") if x]
        case(got and all(x == 3 for x in got), f"{name}: {count} ticks of {sorted(set(got))} HP (Daggerfall 1)")
    case(len(ticks) == 2 and " done" in v, "the run finished")
    # DRLA's own packages print startup "Script error" lines in every run; ours are the ones naming doomerfall.
    ours = [l for l in c.splitlines() if "Script error" in l and "doomerfall" in l.lower()]
    case(not ours and not any(k in c for k in FATAL), "no Doomerfall script errors and no fatal errors in Doom")
    for line in v.splitlines():
        if " error " in line:
            print(line[:400])
    print(f"RESULT healing: {sum(results)} passed, {len(results) - sum(results)} failed")


def check():
    runs = REVIEW / "run-check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "60" if mods else "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(runs / f"check-{label}.ini"),
                   "-nosound", "-noautoload", "-skill", "3", "-file", *mods, str(REVIEW / "doomerfall.pk3"), *([str(REVIEW / "doomerfall-drla.pk3")] if mods else []),
                   "+logfile", f"check-{label}", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                   "+map", "E1M1", "+wait 70;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "exit", code, "| lines", len(body.splitlines()), "| E1M1", "E1M1" in body,
              "| script errors", sum("Script error" in l for l in body.splitlines()), "| fatal", sum(any(k in l for k in FATAL) for l in body.splitlines()))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-file", str(REVIEW / "doomerfall.pk3"), "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run", "check", "report"))
args = ap.parse_args()
{"assemble": assemble, "run": run, "check": check, "report": report}[args.command]()
