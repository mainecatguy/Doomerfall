"""Find NPC from Doom's title (findnpc.py assemble first): an existing uzdoom.ini with no Find NPC binding, New Game
from the title through character creation (tools/new_game's real clicks and keys), then, in the game, whatever N is bound
to is run (title.zs; the run passes no binds) and Enter picks the first name the Find NPC window lists.

usage: quiet_run.py --timeout 240 --cwd <repo> -- python tools/find_npc/title.py
(the whole script on quiet_run's desktop, where the New Game driver can find Doom's window)
"""
import re
import shutil
import sys
import threading
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "new_game"))

argv, sys.argv = sys.argv, [sys.argv[0], "check"]
fn = {"__file__": str(HERE / "findnpc.py"), "__name__": "findnpc_defs"}
exec(compile((HERE / "findnpc.py").read_text().split("\nap = argparse.ArgumentParser()")[0], "findnpc.py", "exec"), fn)
REVIEW = fn["REVIEW"]
run = REVIEW / "test-run"
harness = run / "title.pk3"
sys.argv = [sys.argv[0], "--review", str(REVIEW), "--inside-quiet", "--drla", "--dfu-flag", "-dfmute", "--limit", "150", "--wait-df", 'findnpc: request*1000',
            "--uz-flag", "-file", "--uz-flag", str(harness), "create"]
import run_new_game as ng  # noqa: E402  (reads the options above)


def main():
    sys.stdout = open(run / "title-result.txt", "w", buffering=1)  # quiet_run shows no output of its children
    run.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "title.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FNTitle" }\n')
    ini = run / "test.ini"
    ini.unlink(missing_ok=True)
    code = fn["plain"](run, ini, "title-existing", [REVIEW / "doomerfall.pk3"], [], "DOOM2.WAD", "MAP01")
    before = fn["bindings"](ini)
    had = code == 0 and "[Doom.Bindings]" in fn["read"](ini) and "dd_findnpc" not in before
    shutil.copy2(ini, run / "title-before.ini")
    uz_log, df_log, console, launcher = (run / n for n in ("create-uz.log", "create-df.log", "log-log-create-txt.txt", "create-launcher.log"))
    for path in (uz_log, df_log, console):
        path.unlink(missing_ok=True)
    read = fn["read"]
    seen = {}

    def pick():
        end = time.time() + 140
        while time.time() < end:
            m = re.search(r'findnpc: request \d+ "" \(list\): (\d+) matches', read(df_log))
            if m and "FNKEY" in read(console):
                time.sleep(1.5)
                seen["listed"] = int(m.group(1))
                seen["rows"] = re.findall(r"findnpc: match \d+ target \d+ id \S+ at \S+ \S+: (.*)", read(df_log))
                hwnd = ng.doom_window(launcher)
                if hwnd:
                    ng.key(hwnd, fn["VK_ENTER"] if seen["listed"] else fn["VK_ESC"])
                    time.sleep(3.0)
                    seen["picked"] = re.findall(r"findnpc: (marker on .*|elsewhere: .*)", read(uz_log))
                break
            uz = read(uz_log)
            arrived = uz[uz.find("both games running"):] if "both games running" in uz else ""
            box = arrived.rfind("Daggerfall opened menu 7")
            if box >= 0 and "ui: closed" not in arrived[box:] and "FNKEY" not in read(console):  # a new character's popups
                hwnd = ng.doom_window(launcher)
                if hwnd:
                    time.sleep(1.0)
                    ng.SURFACE[:] = [320, 200]
                    ng.click(hwnd, 160, 100)  # click-anywhere boxes; Enter for the rest
                    ng.key(hwnd, fn["VK_ENTER"])
            time.sleep(0.2)
        # Both games have been checked; let the New Game driver's wait end now.
        ng.WAIT_COUNT = 0

    threading.Thread(target=pick, daemon=True).start()
    ng.main()
    key = re.search(r"FNKEY N=\[(.*?)\] map=(\S+)", read(console))
    results = [
        (had, f"an existing config from a plain launch (exit {code}) with no Find NPC binding"),
        ("asked Daggerfall" in read(uz_log) or "both games running" in read(uz_log), "New Game from Doom's title reached the game"),
        (key and key.group(1) == "dd_findnpc", f"N is Find NPC in that config: {key and key.groups()}"),
        ("listed" in seen, f"N opens Find NPC, which asks Daggerfall for the quest NPCs: {seen.get('listed')} listed {seen.get('rows')}"),
        (seen.get("picked") or seen.get("listed") == 0, f"Enter picks the first one: {seen.get('picked')}"),
    ]
    for ok, what in results:
        print("CASE", "pass" if ok else "FAIL", what)
    bad = sum(not ok for ok, _ in results)
    print(f"RESULT: {len(results) - bad} passed, {bad} failed")


main()
