"""Launches the review demo's play.bat (findnpc.py assemble first) and checks it from its own logs in play/.

usage: quiet_run.py --timeout 180 --cwd <repo> -- python tools/find_npc/demo.py
The copy it runs differs from play.bat only by what is appended to the launcher line: no sound or focus
(-nosound, -noactivate, -dfmute), a console log, and title.zs, which runs N's binding once the town is calm (a posted
key does not reach Doom during play). Writes run-demo/result.txt and stops the games by their own pids.
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "new_game"))
import run_new_game as ng  # noqa: E402  (its window-message helpers)

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\find-npc-control")
PLAY, OUT = REVIEW / "play", REVIEW / "run-demo"
read = ng.read


def main():
    OUT.mkdir(exist_ok=True)
    out = open(OUT / "result.txt", "w", buffering=1)
    if PLAY.exists():
        shutil.rmtree(PLAY)  # as the owner gets it: no config yet
    harness = OUT / "demo.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "title.zs").read_text().replace("@EXIT@", "0, 0, 0, 0, 0"))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FNTitle" }\n')
    text = (REVIEW / "play.bat").read_text()
    extra = (f'%BINDS% --mod "{harness}" --uzdoom-arg -nosound --uzdoom-arg -noactivate --uzdoom-arg +logfile --uzdoom-arg demo '
             "--dfu-arg -dfmute")
    assert text.count("800 %BINDS%") == 1
    bat = REVIEW / "play-quiet-test.bat"
    bat.write_text(text.replace("800 %BINDS%", "800 " + extra))
    uz_log, df_log, findtest, launcher, console = (PLAY / n for n in ("uz.log", "df.log", "findtest.log", "launcher.log", "log-demo.txt"))
    seen = {}
    try:
        subprocess.call(["cmd", "/c", str(bat)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 140
        while time.time() < end:
            uz = read(uz_log)
            at = uz.rfind("Daggerfall opened menu 7")
            hwnd = ng.doom_window(launcher)
            if hwnd and at >= 0 and "ui: closed" not in uz[at:] and "FNKEY" not in read(console):  # popups, as a player would
                ng.SURFACE[:] = [int(v) for v in re.findall(r"opened menu 7 at (\d+)x(\d+)", uz)[-1]]
                time.sleep(1.0)
                ng.click(hwnd, 160, 100)
                ng.key(hwnd, 0x0D)
            rows = re.findall(r"findnpc: match \d+ target \d+ id \S+ at \S+ \S+: (.*)", read(df_log))
            if "FNKEY" in read(console) and re.search(r'findnpc: request \d+ "" \(list\): \d+ matches', read(df_log)) and hwnd:
                time.sleep(1.5)
                seen["rows"] = [r.strip() for r in rows]
                index = next((i for i, r in enumerate(seen["rows"]) if "the test building" in r), None)
                if index is not None:
                    for _ in range(index):
                        ng.key(hwnd, 0x28)
                    ng.key(hwnd, 0x0D)
                    time.sleep(4.0)
                    seen["picked"] = re.findall(r"findnpc: (marker on .*|elsewhere: .*)", read(uz_log))
                break
            time.sleep(0.2)
    finally:
        for pid in re.findall(r"started (?:UZDoom|Daggerfall Unity) pid (\d+)", read(launcher)):  # this run's own games
            subprocess.call(["taskkill", "/F", "/T", "/PID", pid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        bat.unlink(missing_ok=True)
    key = re.search(r"FNKEY N=\[(.*?)\] map=(\S+)", read(console))
    results = [
        ("attached to session" in read(df_log) and "UZDoom is live" in read(df_log), "both games arrive"),
        ("findnpc: bound N to Find NPC" in read(uz_log) and key and key.group(1) == "dd_findnpc", f"N gets bound: {key and key.groups()}"),
        ("FT quest" in read(findtest), f"the two test quests are seeded: {read(findtest).splitlines()[1:4]}"),
        (any("the test building" in r for r in seen.get("rows", [])), f"Find NPC lists the test building: {seen.get('rows')}"),
        (any(re.search(r"marker on .*the test building.*, target kind 3 ", p) for p in seen.get("picked", [])), f"picking them marks the building: {seen.get('picked')}"),
    ]
    for ok, what in results:
        print("CASE", "pass" if ok else "FAIL", what, file=out)
    bad = sum(not ok for ok, _ in results)
    print(f"RESULT: {len(results) - bad} passed, {bad} failed", file=out)


main()
