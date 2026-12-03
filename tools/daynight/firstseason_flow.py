"""First place after loading a real save, through the normal -dfflow start (title, then Daggerfall's Load window).

usage: firstseason_flow.py OUT NAME UZDOOM --source SAVEFOLDER [--month M] [--seconds S]

Copies a plain Daggerfall save (read only) into OUT/dfu's portable saves. --month moves its clock by whole months to
month M (0 Morning Star, winter; 6 Sun's Height, summer), keeping the day and hour. Cold paired launch through the
launcher (minimized, private desktop) with -dfflow on both sides and no hint line; the plain-load test flags open the
Load window from Doom's title and pick the save (DoomerfallPlainLoadTest.cs, as tools/plain_load). Empty town cache
OUT/cache-NAME, so the first place is converted in whatever season Doom has then. Doom screenshots every 3 s.
Prints the season lines and the order of Daggerfall's sky lines against Doom's load and map lines. Uses
firstseason.py's stage (OUT/dfu, OUT/uzdoom) and the integration stage's launcher and mods, read only.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch23-stage")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
MONTH_SECONDS = 30 * 24 * 3600
# light_shots' view harness (read only): "netevent lt_view 2" stands the player at a fixed wide view of DDT07154.
HARNESS = Path(r"D:\dev\DoomDaggerfall-loop\review\daynight-sync\winter-night-clear\lt_harness.pk3")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def make_save(out, source, name, month):
    target = out / "dfu" / "PortableAppdata" / "Saves" / "SAVE950"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(source, target)
    info = json.loads((target / "SaveInfo.txt").read_text())
    info["saveName"] = "Season" + name
    (target / "SaveInfo.txt").write_text(json.dumps(info, indent=4))
    data = json.loads((target / "SaveData.txt").read_text())
    t = data["dateAndTime"]["gameTime"]
    if month is not None:
        t += (month - (t // MONTH_SECONDS) % 12) * MONTH_SECONDS
        data["dateAndTime"]["gameTime"] = t
        (target / "SaveData.txt").write_text(json.dumps(data, indent=4))
    print(f"save Season{name}: month {(t // MONTH_SECONDS) % 12}, hour {(t // 3600) % 24}")
    return "Season" + name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("name")
    ap.add_argument("uzdoom")
    ap.add_argument("--source", required=True)
    ap.add_argument("--month", type=int)
    ap.add_argument("--seconds", type=int, default=90)
    a = ap.parse_args()
    out = Path(a.out)
    save = make_save(out, Path(a.source), a.name, a.month)
    runs = out / "run"
    shots = runs / f"{a.name}-shots"
    shutil.rmtree(shots, ignore_errors=True)
    shots.mkdir(parents=True)
    cache = out / f"cache-{a.name}"
    shutil.rmtree(cache, ignore_errors=True)
    uz_log, df_log, console, launcher = runs / f"{a.name}-uz.log", runs / f"{a.name}-df.log", runs / f"log-{a.name}.txt", runs / f"{a.name}-launcher.log"
    for path in (uz_log, df_log, console, launcher, runs / f"{a.name}.ini"):
        path.unlink(missing_ok=True)
    (runs / f"{a.name}.cfg").write_text("".join(f'alias fsshot{i} "netevent lt_view 2; wait 5; screenshot; wait 100; fsshot{i + 1}"\n' for i in range(40))
                                        + 'alias fsshot40 ""\nfsshot0\n')
    (runs / "saves").mkdir(exist_ok=True)
    uz = ["-config", str(runs / f"{a.name}.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(uz_log), "-dfflow",
          "-dfplainloadtest", "once", "-dfuitest", "0", "-ddtowncache", str(cache),
          "-ddconverter", str(STAGE / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", a.name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+screenshot_type", "png", "+screenshot_dir", str(shots),
          "+vid_scalemode", "5", "+vid_scale_customwidth", "960", "+vid_scale_customheight", "540", "+exec", f"{a.name}.cfg"]
    df = ["-dfbridgelog", str(df_log), "-dfflow", str(GAME / "DAGGER"), "-dfplainloadtest", save,
          "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    command = [sys.executable, QUIET, "--timeout", str(a.seconds + 10), "--", str(STAGE / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", a.uzdoom, "--dfu", str(out / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [STAGE / "data" / n for n in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad",
                                                                     "privateershold_mesh.pk3", "privateershold_doors.pk3")] \
            + [STAGE / "dfitems.pk3", STAGE / "doomerfall.pk3", STAGE / "doomerfall-drla.pk3", HARNESS]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    start = time.time()
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, arrived = "timeout", None
    while time.time() < start + a.seconds and proc.poll() is None:
        time.sleep(0.5)
        if any(k in read(console) for k in FATAL):
            reason = "fatal"
            break
        if arrived is None and "plain load: both games running" in read(df_log):
            arrived = time.time()
        if arrived and time.time() > arrived + 15:
            reason = "arrived"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason, f"after {time.time() - start:.0f} s")
    events = []
    for line in read(df_log).splitlines():
        if re.search(r"world look sky|plain load|load ready|SaveLoad|loaded save", line):
            events.append(("df", line))
    for line in read(uz_log).splitlines():
        if re.search(r"first place|plain load|attached", line):
            events.append(("uz", line))
    for kind, line in sorted(events, key=lambda e: float(e[1].split()[0]) if re.match(r"[\d.]+ ", e[1]) else 0):
        print(kind, line[:170])
    for line in read(console).splitlines():
        if re.match(r"DDTCACHE season|DDTOWN (active|season)|DDHORIZON ground|.* - Daggerfall Location|\[bridge\] (first place|plain load)", line) \
                or any(k in line for k in FATAL):
            print("console", line[:170])
    print("screenshots:", len(list(shots.glob("*.png"))), "in", shots)


if __name__ == "__main__":
    main()
