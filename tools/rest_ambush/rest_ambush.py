"""A rest in a dungeon interrupted by one of Daggerfall's random encounters, spawned in Doom as a pack (random encounters card).

usage: rest_ambush.py assemble | run | check
assemble builds review\\rest-ambush from review\\rest-enemies (data, dfitems.pk3, portable Daggerfall Unity) with this
checkout's UZDoom, launcher and bridge (built in this lane's ..\\DoomDaggerfall-build), Daggerfall Unity build and
doomerfall.pk3, and writes the demo play.bat.
run: town start with DRLA, into Privateer's Hold. The packs hunt the player for 10 s (god mode), so Doom raises
Daggerfall's enemy alert; the rest key is refused. Every monster is calmed and killed (the alert stays, as when a player
gets away). Rest Until Healed: Daggerfall's -dfambushtest makes its 1-in-36 ambush roll certain while the alert is up,
so the first spawn window rolls an encounter. Daggerfall must pick the enemy, Doom must spawn a pack, and the rest must
end with Daggerfall's "enemy" message. The pack is counted in Doom, killed, and the leader's death must roll its drop.
check runs DOOM.WAD E1M1 with no bridge, stock and with DRLA, and -norun (tools/rest_enemies check, on this folder).
"""
import importlib.util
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

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\rest-ambush")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\rest-enemies")
LANE_BUILD = REPO.parent / "DoomDaggerfall-build"
tc.REVIEW = REVIEW
QUIET, GAME, MODS, DRLA, FATAL = tc.QUIET, tc.GAME, tc.MODS, tc.DRLA, tc.FATAL
REST_KEY = 0x5A  # Z, bound to netevent df_rest
HEALED_BUTTON = (160, 75)   # tools/rest: Rest Until Healed in Daggerfall's 320x200 layout
MESSAGE_CLICK = (160, 100)
read = tc.read

spec = importlib.util.spec_from_file_location("rest_enemies_tool", REPO / "tools" / "rest_enemies" / "rest_enemies.py")
rest_enemies = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rest_enemies)
rest_enemies.REVIEW = REVIEW
rest_enemies.tc.REVIEW = REVIEW


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data", "dfu"):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
    shutil.copytree(SOURCE / "data", REVIEW / "data", ignore=shutil.ignore_patterns("work"))
    for name in ("launcher", "bridge"):
        out = LANE_BUILD / name
        subprocess.check_call(["cmake", "-S", str(REPO / name), "-B", str(out), "-G", "Visual Studio 18 2026", "-A", "x64"], stdout=subprocess.DEVNULL)
        subprocess.check_call(["cmake", "--build", str(out), "--config", "Release", "--parallel", "6"], stdout=subprocess.DEVNULL)
    shutil.copytree(LANE_BUILD / "uzdoom" / "Release", REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ilk", "*.lib", "*.exp", "*.ini", "*.log"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
        if (SOURCE / "uzdoom" / dll).exists() and not (REVIEW / "uzdoom" / dll).exists():
            shutil.copy2(SOURCE / "uzdoom" / dll, REVIEW / "uzdoom" / dll)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("Player*.log", "*.pdb"))
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    shutil.copy2(LANE_BUILD / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(LANE_BUILD / "bridge" / "Release" / "doomerfall_bridge.dll", REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64")
    shutil.copy2(SOURCE / "dfu" / "Portable.txt", REVIEW / "dfu")
    shutil.copytree(SOURCE / "dfu" / "PortableAppdata", REVIEW / "dfu" / "PortableAppdata", dirs_exist_ok=True)
    build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.check_call([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    write_demo()
    print("assembled", REVIEW)


def write_demo():
    play = REVIEW / "play"
    command = tc.launch_args(play, tc.size_args(1280, 800) + ["+i_pauseinbackground", "0", "+bind", "z", "netevent df_rest"],
                             ["-dfmute", "-dfambushtest"], False)
    line = " ".join(f'"{a}"' if " " in a or "\\" in a else a for a in command).replace(str(REVIEW) + "\\", "%HERE%")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Random encounters as Doom packs. Town start with DRLA in a 1280x800 window; Privateer's Hold is the dungeon here.\r\n"
        "rem Z opens Daggerfall's rest window. In a dungeon, Daggerfall rolls a rest ambush only after monsters have hunted\r\n"
        "rem you (its enemy alert, which fades after 8 hours or when your hunters die). This demo's test hook makes that roll\r\n"
        "rem certain while the alert is up: let a pack see you, get away from it (or rest after killing monsters that were\r\n"
        "rem not chasing you), and rest. The rest ends with Daggerfall's enemy message and a Doom pack is near you.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
        f"start \"\" {line}\r\n", newline="")


def run():
    runs = REVIEW / "run" / "ambush"
    shutil.rmtree(runs, ignore_errors=True)
    runs.mkdir(parents=True)
    saves = REVIEW / "run" / "saves"
    saves.mkdir(exist_ok=True)
    (runs / "qa").mkdir()
    inbox = runs / "qa" / "inbox.txt"
    inbox.write_text("")
    harness = runs / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@DDOOR@", ", ".join(rest_enemies.dungeon_door()[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "RAHarness" }\n')
    console, uz_log, df_log, views = runs / "log-console.txt", runs / "uz.log", runs / "df.log", runs / "views.log"
    uz = ["-ddqa", str(inbox.parent), "-noactivate", "-nosound", "-noautoload", "-file", str(harness), "+logfile", "console", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+dd_debugmessages", "0",
          "+bind", "z", "netevent df_rest"] + tc.size_args(1280, 800)
    df = ["-dfmute", "-dfresttest", str(views), "-dfambushtest"]
    timeout = 200
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--"] + tc.launch_args(runs, uz, df, True)
    command = [str(saves) if a == str(runs / "saves") else a for a in command]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    results, handled, sent, doom = [], set(), 0, None
    reason, end = "timeout", time.time() + timeout + 3

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    def wait(path, pattern, seconds, start=0):
        stop = time.time() + seconds
        while time.time() < stop and proc.poll() is None:
            m = re.search(pattern, read(path)[start:])
            if m:
                return m
            time.sleep(0.1)
        return None

    def close(uz_at):
        doom.press(REST_KEY)
        if not wait(uz_log, r"ui: closed", 6, uz_at):
            doom.press(0x1B)
            wait(uz_log, r"ui: closed", 4, uz_at)

    try:
        while time.time() < end and proc.poll() is None:
            time.sleep(0.1)
            body = read(console)
            if any(k in body for k in FATAL):
                reason = "fatal"
                break
            if "RADONE" in body:
                reason = "done"
                time.sleep(1.5)
                break
            labels = [l.split()[1] for l in body.splitlines() if l.startswith("RANOW ")]
            pending = [l for l in labels if l not in handled]
            if not pending:
                continue
            label = pending[0]
            handled.add(label)
            if doom is None:
                doom = rest_enemies.window_driver(runs)
            uz_at, df_at, views_at = len(read(uz_log)), len(read(df_log)), len(read(views))
            if label == "alert":
                raised = re.search(r"encounters: enemy alert raised", read(df_log))
                case(raised, "a Doom monster hunting the player raised Daggerfall's enemy alert")
                with open(inbox, "a") as f:
                    f.write(f"r{sent} con netevent df_rest\n")
                top = wait(views, r"top (DaggerfallRestWindow|DaggerfallMessageBox)", 8, views_at)
                case(top and top.group(1) == "DaggerfallMessageBox", f"rest refused beside the hunting packs ({top.group(1) if top else None})")
                time.sleep(0.5)
                close(uz_at)
            elif label == "rest":
                with open(inbox, "a") as f:
                    f.write(f"r{sent} con netevent df_rest\n")
                top = wait(views, r"top DaggerfallRestWindow", 8, views_at)
                case(top, "the rest window opens once no monster is near")
                time.sleep(0.5)
                doom.click(HEALED_BUTTON)
                ambush = wait(df_log, r"encounters: ambush (\w+) (\w+) at doom [^\n]*", 60, df_at)
                case(ambush, f"Daggerfall rolled a rest ambush and picked its enemy ({ambush.group(0) if ambush else None})")
                woke = wait(views, r"top DaggerfallMessageBox", 10, views_at)
                case(woke, "the rest ended with Daggerfall's message")
                time.sleep(0.5)
                doom.click(MESSAGE_CLICK)
                if not wait(uz_log, r"ui: closed", 6, uz_at):
                    close(uz_at)
            elif label == "pack":
                pack = re.findall(r"DDENC spawned (\d+) mooks \((\d+) leaders\)[^\n]*ambushes", read(uz_log))
                count = re.findall(r"RAPACK (\d+) living hostile, (\d+) within 1024 units, (\d+) before the rest", body)
                case(pack and int(pack[-1][0]) >= 1 and int(pack[-1][1]) == 1, f"Doom planned and spawned the ambush as one pack ({pack[-1:] if pack else None})")
                case(count and int(count[-1][0]) > int(count[-1][2]), f"the pack is in the dungeon after the rest ({count[-1:] if count else None})")
            time.sleep(0.5)
            with open(inbox, "a") as f:
                f.write(f"n{sent} con netevent ra_next\n")
            sent += 1
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    print("stopped:", reason)
    df_text = read(df_log)
    for line in read(console).splitlines():
        if line.startswith("RA") or any(k in line for k in FATAL):
            print(line[:220])
    for line in read(uz_log).splitlines():
        if "DDENC" in line and ("ambush" in line or "quest spots" in line or "army spots" in line):
            print("UZ", line[:220])
    for line in df_text.splitlines():
        if "encounters:" in line or "rest:" in line or ("monsters: rolled" in line) or "exception" in line.lower():
            print("DF", line[:220])
    case(reason == "done", f"the run finished ({reason})")
    ambush = re.search(r"encounters: ambush (\w+) (\w+)", df_text)
    leader = "%016x" % ((5 << 61) | ((int(ambush.group(1), 16) & ((1 << 49) - 1)) << 12)) if ambush else None
    rolled = leader and re.search(r"monsters: rolled %s as (\w+)" % leader, df_text)
    case(rolled and rolled.group(1) == ambush.group(2), f"the ambush leader {leader} died and rolled its drop as the enemy Daggerfall picked ({rolled.group(0) if rolled else None})")
    print(f"RESULT rest_ambush: {sum(results)} passed, {len(results) - sum(results)} failed")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "assemble":
        assemble()
    elif command == "run":
        run()
    elif command == "check":
        rest_enemies.check()
    else:
        sys.exit(__doc__)
