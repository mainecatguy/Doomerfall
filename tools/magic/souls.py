"""Magic 5 (Soul Trap) in a paired run with both real games on quiet_run's private desktop.

usage: souls.py assemble | run | report | check
assemble: the review folder (magic.py assemble's layout) with this lane's builds, and play.bat (demo).
run: outside Privateer's Hold with DRLA. Daggerfall's -dfsoultest gives an empty soul gem and "Test Soul Trap" (the nearest
  monster within 4 m, 20 s) and arms it; DoomerfallSoulTest.zs (+set dd_soultest 1) puts a ZombieMan (DRLA's mook) 2 m
  ahead and another 8 m ahead, sends the cast key and kills both (the far one first). Only the near one is trapped, and its soul fills the gem.
  Daggerfall then logs the gem's name and the item maker's Soul Bound list, binds the soul into a dagger, and equips an
  empty Azura's Star. Doom then kills untrapped ZombieMen with the stock Pistol, a Rocket's blast and the Fist (each fired
  by the weapon's own states), then one by another monster and one with no killer; only the player's three kills fill
  the star (Daggerfall empties it after each fill).
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, and -norun.
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\magic5"))
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    env = dict(os.environ, DD_REVIEW=str(REVIEW),
               DD_UZ_BUILD=os.environ.get("DD_UZ_BUILD", str(BUILD / "uzdoom-lane-magic" / "Release")),
               DD_BRIDGE_DLL=os.environ.get("DD_BRIDGE_DLL", str(BUILD / "bridge-lane-magic" / "Release" / "doomerfall_bridge.dll")),
               DD_LAUNCHER=os.environ.get("DD_LAUNCHER", str(BUILD / "launcher-lane-magic" / "Release" / "doomerfall-launcher.exe")))
    subprocess.check_call([sys.executable, str(HERE / "magic.py"), "assemble"], env=env)
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    """play.bat: magic 1's demo launch with Daggerfall's -dfsoultest in demo mode (the gem and spell, once)."""
    text = (REVIEW / "play.bat").read_text()
    launch = [l for l in text.splitlines() if l.startswith("start ")][0]
    launch = launch.replace('--dfu-arg -dfmagictest --dfu-arg "%HERE%play\\magic.log" --dfu-arg demo',
                            '--dfu-arg -dfsoultest --dfu-arg "%HERE%play\\souls.log" --dfu-arg demo')
    assert "-dfsoultest" in launch
    head = [
        "@echo off",
        "rem Magic 5: Soul Trap. Starts outside Privateer's Hold with DRLA. A second after the game starts, a test hook gives you a",
        "rem spellbook, an empty soul gem, full magicka and \"Test Soul Trap\" (the nearest monster within 4 m, 20 s, around you).",
        "rem Walk into Privateer's Hold (the dungeon door is close by), get near a monster, press X (or double click the spell in",
        "rem the spellbook, Backspace) and kill it while it is trapped. The soul gem in your inventory then shows the monster's",
        "rem name, for example \"Soul gem (Former Human)\", and the Mages Guild item maker lists it under Soul Bound.",
        "rem Azura's Star: equip it (empty) and every monster you kill fills it; using it releases the soul.",
    ]
    rest = [l for l in text.splitlines() if not l.startswith("rem ") and l != "@echo off" and not l.startswith("start ")]
    (REVIEW / "play.bat").write_text("\r\n".join(head + rest + [launch]) + "\r\n")


def run():
    d = REVIEW / "run"
    d.mkdir(parents=True, exist_ok=True)
    uz_log, df_log, console, launcher, views = d / "uz.log", d / "df.log", d / "log-souls.txt", d / "launcher.log", d / "souls.log"
    for p in (uz_log, df_log, console, launcher, views):
        p.unlink(missing_ok=True)
    (d / "souls.cfg").write_text("set dd_soultest 1\n")
    uz = ["-noactivate", "-config", str(d / "uz.ini"), "-savedir", str(d / "saves"), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", "souls", "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "DDT07154", "+exec", str(d / "souls.cfg")]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfsoultest", str(views), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    command = [sys.executable, QUIET, "--timeout", "260", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(d), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 250
    try:
        while time.time() < end and proc.poll() is None:
            c = read(console)
            if "DFSOULTEST done" in c or any(k in c for k in FATAL) or "error " in read(views):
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
    v, c, df = read(d / "souls.log"), read(d / "log-souls.txt"), read(d / "df.log")
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    who = {int(t): (cls, tag, int(val)) for t, cls, tag, val in re.findall(r"DFSOULTEST tid (\d+) is (\S+) '([^']*)' value (\d+)", c)}
    case(all(t in who for t in range(201, 209)), f"the test monsters spawned ({who})")
    cast = re.search(r"magic: crowd cast \d+ 'Test Soul Trap' Soul Trap (\d+) enemies (\d+) s (\d+) m, around the caster, cost ([\d.]+)", df)
    case(cast and cast.group(1) == "1" and float(cast.group(4)) < 1, f"the cast key casts Soul Trap through the crowd path, a fraction of magicka ({cast and cast.group(0)})")
    trapped = re.findall(r"DFCC start soultrap \S+ tid (\d+) tics (\d+)", c)
    case([int(t) for t, _ in trapped] == [201] and trapped[0][1] == str(20 * 35), f"only the nearest mook (tid 201) is trapped, for 20 s ({trapped})")
    souls = re.findall(r"DFSOUL (trapped|star) (\S+) tid (\d+) value (\d+) name '([^']*)'", c)
    case([(s[0], int(s[2])) for s in souls] == [("trapped", 201), ("star", 203), ("star", 204), ("star", 205)],
         f"Doom reports the trapped kill and the player's star kills only (not 202 untrapped, 206 a monster's kill, 208 no killer) ({souls})")
    filled = re.search(r"gem filled: type (\d+) doom soul True value (\d+) name '([^']*)' soul '([^']*)'", v)
    mook = who.get(201, ("", "?", -1))
    case(filled and int(filled.group(2)) == mook[2] and filled.group(4) == mook[1] and filled.group(3).endswith(f"({mook[1]})"),
         f"the empty gem holds the killed Doom monster's soul and shows its name ({filled and filled.group(0)}; Doom: {mook})")
    lists = re.findall(r"item maker lists: (.+?) '([^']*)' param (\d+) cost (-?\d+)", v)
    case(filled and any(n == mook[1] and int(p) == int(filled.group(1)) and int(cost) == -mook[2] for _, n, p, cost in lists),
         f"the item maker lists the soul under Soul Bound, its value as points ({lists})")
    bound = re.search(r"bound into a dagger: gem used up (\w+), dagger powers '([^']*)'", v)
    case(bound and bound.group(1) == "True" and "Doom soul" in bound.group(2), f"the item maker's bind uses up the gem ({bound and bound.group(0)})")
    star = re.search(r"star equipped: '(.*?)' is star (\w+), waiting (\w+)", v)
    case(star and star.group(2) == "True" and star.group(3) == "True" and "DFSOULTEST step 2 star flag 1" in c, f"an equipped empty Azura's Star sets Doom's flag ({star and star.group(0)})")
    blows = {int(t): (inf, src, int(pl), int(ex)) for t, inf, src, pl, ex in re.findall(r"DFSOULTEST blow tid (\d+) inflictor (\S+) source (\S+) player (\d) explosion (\d)", c)}
    fired = re.findall(r"DFSOULTEST fire (\S+) at tid (\d+)", c)
    fills = [(int(n), int(val), name) for n, val, name in re.findall(r"star filled (\d+): value (\d+) name '(.*?)', waiting", v)]
    starsouls = [int(s[2]) for s in souls if s[0] == "star"]
    for tid, weapon, how in ((203, "Pistol", "a bullet"), (204, "RocketLauncher", "a rocket's blast"), (205, "Fist", "a punch")):
        b = blows.get(tid)
        kind = b is not None and b[2] == 1 and (b[3] == 1 and b[0].lower() != "none" if tid == 204 else b[3] == 0)
        mon = who.get(tid, ("", "?", -1))
        filled_by = [f for f in fills if f[1] == mon[2] and f[2].endswith(f"({mon[1]})")]
        case((weapon, str(tid)) in fired and kind and tid in starsouls and filled_by,
             f"{how} from the player's {weapon} fills the worn empty star (blow {b}; star fills {filled_by})")
    b6, b8 = blows.get(206), blows.get(208)
    case(b6 and b6[1].lower() != "none" and b6[2] == 0 and 206 not in starsouls, f"a monster's kill does not fill the star (blow {b6})")
    case(b8 and b8[1].lower() == "none" and 208 not in starsouls, f"a death with no killer does not fill the star (blow {b8})")
    case(len(fills) == 3 and "DFSOULTEST done" in c, f"exactly three star fills ({fills})")
    for line in c.splitlines():
        if "Script error" in line or any(k in line for k in FATAL):
            print("uz", line[:200])
    for line in v.splitlines():
        if "error" in line:
            print("df", line[:300])
    print(f"RESULT souls: {sum(results)} passed, {len(results) - sum(results)} failed")


def check():
    runs = REVIEW / "run-check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "60" if mods else "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(runs / f"check-{label}.ini"),
                   "-nosound", "-noautoload", "-skill", "3", "-file", *mods, str(REVIEW / "doomerfall.pk3"), *([str(REVIEW / "doomerfall-drla.pk3")] if mods else []),
                   "+logfile", f"check-{label}", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                   "+map", "E1M1", "+wait 35;netevent df_cast;kill monsters;wait 70;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lines = read(log).splitlines()
        print(label, "exit", code, "| lines", len(lines), "| E1M1", any("E1M1" in l for l in lines), "| DFSOUL lines", sum("DFSOUL" in l for l in lines),
              "| script errors", sum("Script error" in l for l in lines), "| fatal", sum(any(k in l for k in FATAL) for l in lines))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-file", str(REVIEW / "doomerfall.pk3"), "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
{"assemble": assemble, "run": run, "report": report, "check": check}[cmd]()
