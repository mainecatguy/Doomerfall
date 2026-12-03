"""First place after loading a real save, through the normal -dfflow start (title, then Daggerfall's Load window).

usage: firstseason_flow.py OUT NAME UZDOOM --source SAVEFOLDER [--month M] [--seconds S]

Copies a plain Daggerfall save (read only) into OUT/dfu's portable saves. --month moves its clock by whole months to
month M (0 Morning Star, winter; 6 Sun's Height, summer), keeping the day and hour. Cold paired launch through the
launcher (minimized, private desktop) with -dfflow on both sides and no hint line; the plain-load test flags open the
Load window from Doom's title and pick the save (DoomerfallPlainLoadTest.cs, as tools/plain_load). Empty town cache
OUT/cache-NAME, so the first place is converted in whatever season Doom has then. A view harness (HARNESS_ZS) lifts
the player above each map and screenshots it.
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
import zipfile
from pathlib import Path

STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch23-stage")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
MONTH_SECONDS = 30 * 24 * 3600
# View harness (test only, loaded as a mod by this tool): on every map other than the title, from its 5th tic it lifts
# the player 320 units above the floor where they stand, pitched 30 degrees down, and takes a screenshot after 1 s and
# then every 2 s (six in all), so the shots show the ground and houses whatever wall the save faces. The first shot
# comes before a Daggerfall popup (which pauses Doom's world) can open. Logs FSVIEW lines to the console log.
HARNESS_ZS = """version "4.14"
class FSView : StaticEventHandler
{
	String curMap;
	int timer, shots;
	double baseZ;

	override void WorldTick()
	{
		let p = players[0].mo;
		if (!p || level.MapName.MakeUpper() == "TITLEMAP") return;
		if (level.MapName != curMap) { curMap = level.MapName; timer = 0; shots = 0; }
		timer++;
		if (timer < 5) return;
		if (timer == 5)
		{
			baseZ = p.floorz;
			Console.Printf("FSVIEW map=%s at %.0f,%.0f,%.0f angle %.0f", curMap, p.pos.x, p.pos.y, p.pos.z, p.angle);
		}
		players[0].cheats |= CF_GODMODE | CF_NOCLIP | CF_FLY;
		p.bNOTARGET = true;
		p.vel = (0, 0, 0);
		p.SetOrigin((p.pos.x, p.pos.y, baseZ + 320), false);
		p.pitch = 30;
		if ((timer - 5) % 70 == 35 && shots < 6)
		{
			shots++;
			Console.Printf("FSVIEW shot %d map=%s", shots, curMap);
			level.MakeScreenShot();
		}
	}
}
"""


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
    ap.add_argument("--source", help="plain Daggerfall save folder to load through Daggerfall's Load window")
    ap.add_argument("--month", type=int)
    ap.add_argument("--seconds", type=int, default=90)
    ap.add_argument("--save-to", help="after arriving, make one bundled save (Doom and Daggerfall halves) to this file "
                                      "through -dfsavetest, then quit; no view harness")
    ap.add_argument("--loadgame", help="instead of --source: cold-load this bundled save with -loadgame")
    a = ap.parse_args()
    out = Path(a.out)
    if not a.source and not a.loadgame:
        ap.error("give --source or --loadgame")
    save = make_save(out, Path(a.source), a.name, a.month) if a.source else None
    runs = out / "run"
    shots = runs / f"{a.name}-shots"
    shutil.rmtree(shots, ignore_errors=True)
    shots.mkdir(parents=True)
    cache = out / f"cache-{a.name}"
    shutil.rmtree(cache, ignore_errors=True)
    uz_log, df_log, console, launcher = runs / f"{a.name}-uz.log", runs / f"{a.name}-df.log", runs / f"log-{a.name}.txt", runs / f"{a.name}-launcher.log"
    for path in (uz_log, df_log, console, launcher, runs / f"{a.name}.ini"):
        path.unlink(missing_ok=True)
    harness = runs / "fsview.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", HARNESS_ZS)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FSView" }\n')
    (runs / "saves").mkdir(exist_ok=True)
    start_args = ["-loadgame", a.loadgame] if a.loadgame else ["-dfplainloadtest", "once"]
    if a.save_to:
        Path(a.save_to).unlink(missing_ok=True)
        start_args += ["-dfsavetest", a.save_to]
    uz = ["-config", str(runs / f"{a.name}.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(uz_log), "-dfflow",
          *start_args, "-dfuitest", "0", "-ddtowncache", str(cache),
          "-ddconverter", str(STAGE / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", a.name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+screenshot_type", "png", "+screenshot_dir", str(shots),
          "+vid_scalemode", "5", "+vid_scale_customwidth", "960", "+vid_scale_customheight", "540", "+enablescriptscreenshot", "1"]
    df = ["-dfbridgelog", str(df_log), "-dfflow", str(GAME / "DAGGER"), *(["-dfplainloadtest", save] if save else []),
          "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    command = [sys.executable, QUIET, "--timeout", str(a.seconds + 10), "--", str(STAGE / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", a.uzdoom, "--dfu", str(out / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [STAGE / "data" / n for n in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad",
                                                                     "privateershold_mesh.pk3", "privateershold_doors.pk3")] \
            + [STAGE / "dfitems.pk3", STAGE / "doomerfall.pk3", STAGE / "doomerfall-drla.pk3"] + ([] if a.save_to else [harness]):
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
        if arrived is None and not a.save_to and ("plain load: both games running" in read(df_log) or "FSVIEW map=DDT" in read(console)):
            arrived = time.time()
        if arrived and time.time() > arrived + 25:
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
        if re.search(r"first place|plain load|attached|save|load", line) and "hp: sent" not in line:
            events.append(("uz", line))
    for kind, line in sorted(events, key=lambda e: float(e[1].split()[0]) if re.match(r"[\d.]+ ", e[1]) else 0):
        print(kind, line[:170])
    for line in read(console).splitlines():
        if re.match(r"DDTCACHE season|DDTOWN (active|season)|DDHORIZON ground|FSVIEW|.* - Daggerfall Location|\[bridge\] (first place|plain load)", line) \
                or any(k in line for k in FATAL):
            print("console", line[:170])
    print("screenshots:", len(list(shots.glob("*.png"))), "in", shots)


if __name__ == "__main__":
    main()
