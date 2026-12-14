"""Tests Doomerfall's default keys (UZDoom/src/dd_defaultkeys.cpp), with both real games on quiet_run's private desktop.

usage: defaultkeys.py assemble | press | keys | check
assemble: the review folder (D:\\dev\\DoomDaggerfall-loop\\review\\default-keys) from this lane's UZDoom build, the
          Doomerfall pk3s built from this checkout, and Daggerfall Unity, the launcher and data from SOURCE.
press: a paired run from a fresh config (no ini). Once the layout is applied, posts each layout key to Doom's window and
       checks, from the harness log, that its command ran (a network event, a menu, or crouching), then quits through
       F10 and Y so the config is saved, and dumps its [Doom.Bindings] to run/bindings-fresh.txt.
keys: paired runs from existing configs: an older Doomerfall install's binds move to the new layout, the player's own
      binds stay; a config that has the layout keeps later changes (unbinding, moving).
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, with the mod: no Doomerfall key is bound, T stays chat
       and Tab the automap; and -norun.
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\default-keys")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\townspeople-hangouts")  # dfu (with the bridge), launcher, data, dfitems
# No Daggerfall, bridge or launcher change in this work: a Daggerfall Unity build and the launcher and bridge builds
# that match this checkout's bridge layout (current integration).
DFU = Path(r"D:\dev\DoomDaggerfall-loop\review\look-reach-30\dfu")
NATIVE = Path(r"D:\dev\DoomDaggerfall-build\play-20261213")
UZ_BUILD = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-keybinds\Release")
SOUND = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-launcher\Release")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")

# The layout's Daggerfall keys and what they run (dd_defaultkeys.cpp), plus the UZDoom defaults the layout keeps.
LAYOUT = {"t": "netevent df_fast_travel", "h": "netevent df_transport", "z": "netevent df_rest", "n": "dd_findnpc",
          "y": "netevent df_status", "i": "netevent df_inventory", "j": "netevent df_journal", "k": "netevent df_skills",
          "c": "netevent df_character", "b": "netevent df_spellbook", "m": "netevent df_map", "g": "netevent df_cast",
          "v": "netevent df_change_ammo", "q": "netevent df_info", "x": "crouch", "tab": "togglemap",
          "f": "netevent dd_kick"}  # F: layout 2 (the kick card)
STOCK = {"w": "+forward", "a": "+moveleft", "s": "+back", "d": "+moveright", "shift": "+speed", "capslock": "toggle cl_run",
         "space": "+jump", "ctrl": "+crouch", "e": "+use", "r": "+reload", "mouse1": "+attack", "mouse2": "+altattack",
         "mouse3": "+zoom", "mwheeldown": "weapnext", "mwheelup": "weapprev", "1": "slot 1", "0": "slot 0", "`": "toggleconsole",
         "escape": None, "pause": "pause", "f1": "menu_help", "f2": "menu_save", "f3": "menu_load", "f4": "menu_options",
         "f5": "menu_display", "f6": "quicksave", "f7": "menu_endgame", "f8": "togglemessages", "f9": "quickload",
         "f10": "menu_quit", "f11": "bumplight", "f12": "spynext", "-": "sizedown", "equals": "sizeup", "leftbracket": "invprev",
         "rightbracket": "invnext", "mwheelleft": "invprev", "mwheelright": "invnext", "enter": "invuse", "\\": "+showscores"}
FREE = ["backspace", "u", "o", "p", "semicolon", "rshift", "rctrl", "ralt", "alt", "lwin", "rwin", "mouse4", "mouse5"]
OLD = {"q": "netevent df_info", "i": "netevent df_inventory", "k": "netevent df_fast_travel", "j": "netevent df_journal",
       "z": "netevent df_rest", "p": "netevent df_character", "backspace": "netevent df_spellbook", "y": "netevent df_status",
       "t": "netevent df_transport", "u": "netevent df_skills", "x": "netevent df_cast"}  # the old play folder's binds
# What each posted key must show in the harness log. Window keys must also open a Daggerfall menu (uz log).
# The engine takes the df_ network events before ZScript, so their evidence is the engine's own log lines: Daggerfall
# opening a window (bridge log, after that key's press), or the cast and change ammo lines. Q (Info) logs nothing when
# nothing is looked at, so only its binding is checked.
PRESS = [("g", r"magic: df_cast"), ("f", r"kick: started with"), ("v", r"doomitems: change ammo key"), ("x", r"DKCROUCH 1"),
         ("x", r"DKCROUCH -1"), ("n", r"DKMENU DoomerfallFindNpcMenu"), ("tab", r"tween menu opened"),
         ("t", ""), ("h", ""), ("z", ""), ("y", ""), ("i", ""), ("j", ""), ("k", ""), ("c", ""), ("b", ""), ("m", "")]
VK = {"tab": 0x09, "escape": 0x1B, "f1": 0x70, "f10": 0x79}
WINDOWS = set("thzyijkcbm")


def read(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def bindings(ini):
    """{key: command} from the [Doom.Bindings] section of a saved config."""
    text = read(ini)
    body = text.split("[Doom.Bindings]", 1)[1].split("\n[", 1)[0] if "[Doom.Bindings]" in text else ""
    return {k.strip().lower(): v.strip() for k, v in (l.split("=", 1) for l in body.splitlines() if "=" in l)}


def write_bindings(ini, binds):
    """Replaces the [Doom.Bindings] section of a config with binds."""
    text = read(ini)
    head, rest = text.split("[Doom.Bindings]", 1) if "[Doom.Bindings]" in text else (text + "\n", "\n")
    tail = rest.split("\n[", 1)[1] if "\n[" in rest else ""
    body = "".join(f"{k}={v}\n" for k, v in binds.items())
    Path(ini).write_text(head + "[Doom.Bindings]\n" + body + ("\n[" + tail if tail else ""))


def harness():
    path = REVIEW / "run" / "dkharness.pk3"
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "DKHarness" }\n')
    return path


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", UZ_BUILD), ("dfu", DFU), ("data", SOURCE / "data")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log", "work"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
        shutil.copy2(SOUND / dll, REVIEW / "uzdoom" / dll)
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    shutil.copy2(NATIVE / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(NATIVE / "bridge" / "Release" / "doomerfall_bridge.dll", REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll")
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    mods = " ".join(f'--mod "{MODS / n}"' for n in DRLA)
    data = " ".join(f'--mod "%HERE%data\\{n}"' for n in DATA)
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Default keys: starts in the town outside Privateer's Hold with a fresh config each time (play\\uzdoom.ini is\r\n"
        "rem deleted first; keep-config.bat keeps yours). Try the keys in manual.md, Keys: T fast travel, H transport,\r\n"
        "rem Z rest, N Find NPC, Tab the four-way menu, Y status, I inventory, J journal, K skills, C character, B\r\n"
        "rem spellbook, M map, G cast, V change ammo, Q info, X toggle crouch. Options, Customize Controls shows them.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\\saves\" mkdir \"%HERE%play\\saves\"\r\n"
        "if not \"%1\"==\"keep\" del /q \"%HERE%play\\uzdoom.ini\" 2>nul\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" "
        f"--iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {mods} {data} --mod \"%HERE%dfitems.pk3\" --mod \"%HERE%doomerfall.pk3\" "
        "--mod \"%HERE%doomerfall-drla.pk3\" --uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
        "--uzdoom-arg -config --uzdoom-arg \"%HERE%play\\uzdoom.ini\" --uzdoom-arg -savedir --uzdoom-arg \"%HERE%play\\saves\" "
        "--uzdoom-arg -dfbridgelog --uzdoom-arg \"%HERE%play\\uz.log\" --uzdoom-arg -ddtowncache --uzdoom-arg \"%HERE%data\\cache\" "
        "--uzdoom-arg -ddconverter --uzdoom-arg \"%HERE%data\\converter\\DungeonConverter.exe\" "
        f"--uzdoom-arg -ddarena2 --uzdoom-arg \"{GAME / 'DAGGER' / 'ARENA2'}\" --uzdoom-arg -skill --uzdoom-arg 3 "
        f"--uzdoom-arg +map --uzdoom-arg DDT{GROUP:05d} --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 "
        f"--dfu-arg -dfbridgelog --dfu-arg \"%HERE%play\\df.log\" --dfu-arg -dfsynctest --dfu-arg \"{GAME / 'DAGGER'}\" "
        "--dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800\r\n")
    (REVIEW / "keep-config.bat").write_text("@echo off\r\nrem The same as play.bat, but keeps play\\uzdoom.ini (your own key changes).\r\ncall \"%~dp0play.bat\" keep\r\n")


def paired(cwd, ini, label, files=(), wait="+wait 1050;quit", extra=()):
    """Starts a paired run into the town on quiet_run's desktop. Returns (process, uz log, console log, launcher log)."""
    cwd.mkdir(parents=True, exist_ok=True)
    logs = (cwd / f"uz-{label}.log", cwd / f"log-{label}.txt", cwd / f"launcher-{label}.log")
    for log in logs:
        log.unlink(missing_ok=True)
    uz = ["-noactivate", "-config", str(ini), "-savedir", str(cwd / "saves"), "-dfbridgelog", str(logs[0]), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", label, "+vid_fullscreen", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          *extra, "+map", f"DDT{GROUP:05d}", wait]
    df = ["-dfbridgelog", str(cwd / f"df-{label}.log"), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    command = [sys.executable, QUIET, "--timeout", "240", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(cwd), "--log", str(logs[2])]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3", *files]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), logs


class Cases:
    def __init__(self):
        self.results = []

    def case(self, ok, what):
        self.results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what, flush=True)

    def summary(self):
        print(f"RESULT: {sum(self.results)} passed, {len(self.results) - sum(self.results)} failed")


def wait_for(proc, path, pattern, seconds, start=0, console=None):
    end = time.time() + seconds
    while time.time() < end and proc.poll() is None:
        if re.search(pattern, read(path)[start:]):
            return True
        if console and any(k in read(console) for k in FATAL):
            return False
        time.sleep(0.2)
    return bool(re.search(pattern, read(path)[start:]))


def press():
    c = Cases()
    run = REVIEW / "run" / "press"
    ini = run / "fresh.ini"
    ini.unlink(missing_ok=True)
    order = [k for k, _ in PRESS if k != "x"] + ["x"]
    # Window messages don't reach UZDoom's game input, so the engine's -ddkeytest posts each key into its event queue
    # (dd_defaultkeys_test.cpp), presses it again to close what it opened, and quits so the config is saved.
    proc, (uz, console, launcher) = paired(run, ini, "press", [harness()], "+wait 14000;quit", ["-ddkeytest", " ".join(order)])
    try:
        proc.wait(240)
    except subprocess.TimeoutExpired:
        subprocess.call(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log, bridge = read(console), read(uz)
    c.case(re.search(r"keys: default layout 2 applied \(config had 0\)", bridge), "fresh config: the layout is applied once Daggerfall runs")
    c.case("keytest: done" in bridge, "every key was pressed, then the game quit")
    presses = re.split(r"keytest: press ", bridge)[1:]
    pressed = {p.split()[0].lower(): p for p in presses}
    for key, pattern in PRESS:
        if key in WINDOWS or key == "tab":
            # The bridge's answer to the window request that key sent: opened, refused (Daggerfall not in play), or closed at once (the
            # spellbook, when the character carries none).
            got = re.search(r"Daggerfall opened menu|ui: open refused[^\n]*|ui: closed \(choice made\), 0 frames", pressed.get(key, ""))
            c.case(got or re.search(pattern or "^$", log) and pattern, f"{key.upper()} -> window request reached the bridge: {got and got.group(0)}")
            continue
        c.case(re.search(pattern, log), f"{key.upper()} -> {pattern}")
    binds = bindings(ini)
    (REVIEW / "run" / "bindings-fresh.txt").write_text("".join(f"{k}={v}\n" for k, v in sorted(binds.items())))
    c.case(binds and all(binds.get(k) == v for k, v in LAYOUT.items()), f"fresh config saved with the layout: {[(k, binds.get(k)) for k, v in LAYOUT.items() if binds.get(k) != v]} wrong")
    c.case(all(v is None or binds.get(k) == v for k, v in STOCK.items()), f"Doom's keys kept: {[(k, binds.get(k)) for k, v in STOCK.items() if v and binds.get(k) != v]} wrong")
    c.case(re.search(r"(?m)^L=drla_pda\s*$", read(ini).split("[Doom.DoomRLArsenalSection.Bindings]", 1)[-1].split("\n[", 1)[0]),
           "L is DRLA's PDA (saved in DRLA's own key section)")
    c.case(not any(binds.get(k) for k in FREE), f"free keys unbound: {[(k, binds[k]) for k in FREE if binds.get(k)]}")
    c.case(re.search(r"(?mi)^dd_keys_layout=2\s*$", read(ini)), "dd_keys_layout=2 saved")
    c.case(not any(k in read(console) for k in FATAL), "no fatal error")
    c.summary()


def quit_run(cwd, ini, label):
    proc, (uz, console, _) = paired(cwd, ini, label)
    try:
        proc.wait(240)
    except subprocess.TimeoutExpired:
        subprocess.call(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return read(uz), read(console)


def keys():
    c = Cases()
    run = REVIEW / "run" / "keys"
    run.mkdir(parents=True, exist_ok=True)
    old = run / "old.ini"
    old.unlink(missing_ok=True)
    # An older install: a plain launch makes the config (no bridge: nothing changes), then the old play folder's binds,
    # a rest key the player moved to O, and H bound by the player to something else.
    code = plain(run, old, "old-plain", [MODS / n for n in DRLA] + [REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"], [])
    binds = bindings(old)
    c.case(code == 0 and binds.get("t") == "messagemode" and binds.get("tab") == "togglemap" and "drla_pda" in read(old) and not binds.get("g"),
           f"plain Doom with the mod and DRLA: Doom's and DRLA's keys, no Doomerfall keys (exit {code}, t={binds.get('t')} tab={binds.get('tab')} v={binds.get('v')} g={binds.get('g')})")
    binds.update(OLD)
    binds.pop("z")
    binds["o"] = "netevent df_rest"
    binds["h"] = "echo mine"
    write_bindings(old, binds)
    uz, _ = quit_run(run, old, "old")
    b = bindings(old)
    want = {"g": "netevent df_cast", "x": "crouch", "t": "netevent df_fast_travel", "k": "netevent df_skills", "c": "netevent df_character",
            "b": "netevent df_spellbook", "m": "netevent df_map", "v": "netevent df_change_ammo", "q": "netevent df_info", "i": "netevent df_inventory",
            "j": "netevent df_journal", "y": "netevent df_status", "n": "dd_findnpc", "o": "netevent df_rest", "h": "echo mine", "tab": "togglemap",
            "f": "netevent dd_kick"}
    c.case(all(b.get(k) == v for k, v in want.items()), f"older install moved to the layout, player's O and H kept: {[(k, b.get(k)) for k, v in want.items() if b.get(k) != v]} wrong")
    c.case(not any(b.get(k) for k in ("p", "backspace", "u", "z")) and "netevent df_transport" not in b.values(),
           f"old keys freed (P, Backspace, U), Z not rest, transport unbound (H taken): {[(k, b.get(k)) for k in ('p', 'backspace', 'u', 'z')]}")
    c.case(re.search(r"keys: h is taken \(echo mine\)", uz, re.I) and re.search(r"netevent df_rest kept on o", uz, re.I) or ("is taken (echo mine)" in read(run / "uz-old.log") and "kept on O " in read(run / "uz-old.log")), "the log names what it kept")
    # Later changes are kept: the player unbinds fast travel and moves the map to P.
    b.pop("t")
    b.pop("m")
    b["p"] = "netevent df_map"
    write_bindings(old, b)
    uz, _ = quit_run(run, old, "later")
    after = bindings(old)
    c.case("keys: " not in uz and not after.get("t") and not after.get("m") and after.get("p") == "netevent df_map",
           f"a config with the layout keeps later changes: t={after.get('t')} m={after.get('m')} p={after.get('p')}")
    # A config from layout 1 (before the kick): only F is added; the player's later changes stay.
    after.pop("f", None)
    write_bindings(old, after)
    old.write_text(re.sub(r"(?mi)^dd_keys_layout=2\s*$", "dd_keys_layout=1", read(old)))
    uz, _ = quit_run(run, old, "layout1")
    l2 = bindings(old)
    c.case(l2.get("f") == "netevent dd_kick" and not l2.get("t") and not l2.get("m") and l2.get("p") == "netevent df_map"
           and re.search(r"(?mi)^dd_keys_layout=2\s*$", read(old)),
           f"a layout 1 config gets F (kick) and keeps the rest: f={l2.get('f')} t={l2.get('t')} m={l2.get('m')} p={l2.get('p')}")
    c.summary()


def plain(cwd, ini, label, files, args, iwad="DOOM.WAD", level="E1M1"):
    """A plain UZDoom launch (no Daggerfall) on quiet_run's desktop: logs to log-<label>.txt, quits after ~3 s."""
    (cwd / f"log-{label}.txt").unlink(missing_ok=True)
    command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(cwd), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / iwad),
               "-config", str(ini), "-nosound", "-noautoload", "-skill", "3", *(["-file", *map(str, files)] if files else []), "+logfile", label,
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", *args, "+map", level, "+wait 105;quit"]
    return subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def check():
    c = Cases()
    runs = REVIEW / "run" / "check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, files in (("stock", []), ("stock-mod", [REVIEW / "doomerfall.pk3"]),
                         ("drla", [MODS / n for n in DRLA]), ("drla-mod", [MODS / n for n in DRLA] + [REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"])):
        ini = runs / f"{label}.ini"
        ini.unlink(missing_ok=True)
        code = plain(runs, ini, label, files, [])
        log = read(runs / f"log-{label}.txt")
        b = bindings(ini)
        ours = [k for k, v in b.items() if v.startswith("netevent df_") or v in ("dd_findnpc", "netevent dd_kick")]
        c.case(code == 0 and "E1M1" in log and not any(k in log for k in FATAL) and b.get("t") == "messagemode" and b.get("tab") == "togglemap"
               and b.get("x") == "crouch" and not ours and "keys: " not in log,
               f"{label}: E1M1 runs (exit {code}), T chat, Tab automap, X crouch, no Doomerfall keys {ours}")
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-stdout"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    c.case(code == 1337, f"-norun exit {code}")
    c.summary()


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "press", "keys", "check"))
args = ap.parse_args()
{"assemble": assemble, "press": press, "keys": keys, "check": check}[args.command]()
