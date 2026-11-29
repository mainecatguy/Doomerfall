"""Find NPC from Doom's title (findnpc.py assemble first): an existing uzdoom.ini with no Find NPC binding, New Game
from the title through character creation (tools/new_game's real clicks and keys), then out of Privateer's Hold into
the town (title.zs), where Daggerfall's -dffindtest starts two quests and puts one quest person in a building here.
A real N key is sent to Doom's window and whether that opens Find NPC is recorded (not a pass/fail case: during play
Doom reads keys from raw input, which posted window messages do not reach). Then whatever N is bound to is run (the run
passes no binds), the driver picks "the test building" with Down and Enter, and Doom must mark that building.

usage: quiet_run.py --timeout 300 --cwd <repo> -- python tools/find_npc/title.py
(the whole script on quiet_run's desktop, where the New Game driver can find Doom's window)
Writes test-run/title-result.txt in the review folder.
"""
import re
import shutil
import sys
import threading
import time
import traceback
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "new_game"))

argv, sys.argv = sys.argv, [sys.argv[0], "check"]
fn = {"__file__": str(HERE / "findnpc.py"), "__name__": "findnpc_defs"}
exec(compile((HERE / "findnpc.py").read_text().split("\nap = argparse.ArgumentParser()")[0], "findnpc.py", "exec"), fn)
REVIEW, read = fn["REVIEW"], fn["read"]
run = REVIEW / "test-run"
harness, findtest = run / "title.pk3", run / "title-findtest.log"
sys.argv = [sys.argv[0], "--review", str(REVIEW), "--inside-quiet", "--drla", "--dfu-flag", "-dfmute", "--dfu-flag", "-dffindtest", "--dfu-flag", str(findtest),
            "--limit", "240", "--wait-df", 'findnpc: request*1000', "--uz-flag", "-file", "--uz-flag", str(harness), "create"]
import run_new_game as ng  # noqa: E402  (reads the options above)

uz_log, df_log, console, launcher = (run / n for n in ("create-uz.log", "create-df.log", "log-log-create-txt.txt", "create-launcher.log"))
VK_N = 0x4E


def box_open():
    """A Daggerfall window that opened by itself (a new character's or a quest's popup) is showing in Doom."""
    uz = read(uz_log)
    uz = uz[uz.find("both games running"):] if "both games running" in uz else ""
    at = uz.rfind("Daggerfall opened menu 7")
    return at >= 0 and "ui: closed" not in uz[at:]


def drive(seen):
    end = time.time() + 230
    ready_since = 0
    while time.time() < end:
        hwnd = ng.doom_window(launcher)
        if hwnd and box_open() and "FNKEY" not in read(console):
            time.sleep(1.0)
            ng.SURFACE[:] = [320, 200]
            ng.click(hwnd, 160, 100)  # click-anywhere boxes; Enter for the rest
            ng.key(hwnd, fn["VK_ENTER"])
            ready_since = 0
        ready = "FNSTREET" in read(console) and "FT quest" in read(findtest) and not box_open()
        ready_since = (ready_since or time.time()) if ready else 0
        if hwnd and ready_since and time.time() - ready_since > 2 and "real_n" not in seen and "FNKEY" not in read(console):
            before = read(uz_log).count("findnpc: request")
            ng.key(hwnd, VK_N)
            time.sleep(3.0)
            seen["real_n"] = read(uz_log).count("findnpc: request") > before
        if "FNKEY" in read(console):
            break
        time.sleep(0.2)
    while time.time() < end:
        if re.search(r'findnpc: request \d+ "" \(list\): (\d+) matches', read(df_log)):
            break
        time.sleep(0.2)
    else:
        return
    time.sleep(1.5)
    rows = [r.strip() for r in re.findall(r"findnpc: match \d+ target \d+ id \S+ at \S+ \S+: (.*)", read(df_log))]
    seen["rows"] = rows
    index = next((i for i, r in enumerate(rows) if "the test building" in r), None)
    hwnd = ng.doom_window(launcher)
    if index is None or not hwnd:
        return
    for _ in range(index):
        ng.key(hwnd, fn["VK_DOWN"])
    ng.key(hwnd, fn["VK_ENTER"])
    time.sleep(4.0)
    seen["picked"] = re.findall(r"findnpc: (marker on .*|elsewhere: .*)", read(uz_log))
    seen["draws"] = read(uz_log).count("findnpc: draw ")


def main():
    run.mkdir(parents=True, exist_ok=True)
    sys.stdout = open(run / "title-result.txt", "w", buffering=1)  # quiet_run shows no output of its children
    with zipfile.ZipFile(REVIEW / "data" / "privateershold_doors.pk3") as z:
        exit_row = next(l.split()[1:6] for l in z.read("DDDUNGN").decode().splitlines() if l.startswith("exit"))
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "title.zs").read_text().replace("@EXIT@", ", ".join(exit_row)))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FNTitle" }\n')
    ini = run / "test.ini"
    ini.unlink(missing_ok=True)
    code = fn["plain"](run, ini, "title-existing", [REVIEW / "doomerfall.pk3"], [], "DOOM2.WAD", "MAP01")
    had = code == 0 and "[Doom.Bindings]" in read(ini) and "dd_findnpc" not in fn["bindings"](ini) and not re.search(r"(?mi)^n=", fn["bindings"](ini))
    shutil.copy2(ini, run / "title-before.ini")
    for path in (uz_log, df_log, console, launcher, findtest):
        path.unlink(missing_ok=True)
    seen = {}

    def worker():
        try:
            drive(seen)
        except Exception:  # noqa: BLE001  (shown in the result file)
            print(traceback.format_exc())
        ng.WAIT_COUNT = 0  # checked: let the New Game driver end the run

    threading.Thread(target=worker, daemon=True).start()
    ng.main()
    key = re.search(r"FNKEY N=\[(.*?)\] map=(\S+)", read(console))
    picked = seen.get("picked") or []
    results = [
        (had, f"an existing config from a plain launch (exit {code}) with N free and no Find NPC binding"),
        ("both games running" in read(uz_log), "New Game from Doom's title reached the game"),
        ("FNSTREET" in read(console) and "FT quest" in read(findtest), f"out of the dungeon into the town, test quests seeded: {read(findtest).split(chr(10))[1:4]}"),
        (key and key.group(1) == "dd_findnpc", f"N is bound to Find NPC in that config: {key and key.groups()}"),
        (any("the test building" in r for r in seen.get("rows", [])), f"Find NPC lists the quest NPCs: {seen.get('rows')}"),
        (any(re.search(r"marker on .*the test building.*, target kind 3 ", p) for p in picked), f"picking the one in the town points at their building: {picked}"),
        (seen.get("draws", 0) > 0, f"the marker is drawn ({seen.get('draws')} draw lines)"),
    ]
    print("NOTE a real N key sent to Doom's window during play opened Find NPC:", seen.get("real_n", "not sent"))
    for ok, what in results:
        print("CASE", "pass" if ok else "FAIL", what)
    bad = sum(not ok for ok, _ in results)
    print(f"RESULT: {len(results) - bad} passed, {bad} failed")


main()
