"""The rain loop and savegames: does a rain loop a savegame restored stop when Daggerfall says there is no loop?

usage: loop_save.py --exe UZDOOM --data PLAYDATA --out DIR [--oldsave SAVE.zds] [--timeout 40]

Doom only on DDOVER01 (overworld.pk3), monsters off, through quiet_run with sound on (the engine keeps no sound
channels with -nosound) and the master volume at 0, so nothing is heard. The harness hand-feeds Daggerfall's world line:
  1. rain (loop 389, AmbientRaining) for about 2 s, then "save rain"     -> rain.zds
  2. no loop (Daggerfall indoors, or dry weather), wait, then load rain.zds (or --oldsave, a save made by an old build
     while it rained), wait about 3 s, then "save after"                  -> after.zds
The verdict reads the "sounds" list of each save: a loop-channel entry in after.zds means the restored loop is still held
although Daggerfall asked for none (the bug of the "infinitelyloopingaudio" save). A ddsnd389 entry in rain.zds means
the loop is still written into savegames.
--soundslots instead checks compat_soundslots 1 (the Compatibility menu's sound slots): with no loop wanted, a looping
saw sound started on the player (CHAN_BODY, remapped to CHAN_WEAPON by that option) must survive about 1 s, then
"save body". A missing entry in body.zds means the loop code stopped the player's other sounds.
Game-derived output: keep OUT outside the repository.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
FATAL = ("FATAL", "VM execution aborted", "Script error", "Execution could not continue")
RAIN = "sky 18 16 0 0 120 4 389 50 40 0"	# index frame stars night ambient weather(4 rain) loop(389) sun elevation winter
HARNESS = """version "4.10"
class LSHarness : EventHandler
{
	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == "ls_saw" && players[0].mo) players[0].mo.A_StartSound("weapons/sawidle", CHAN_BODY, CHANF_LOOPING);
	}
}
"""
DRY = "sky 18 16 0 0 120 0 0 50 40 0"		# the same, no weather and no loop


def loop_sounds(path):
    if not os.path.exists(path):
        return None
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith(".map.json"))
        level = json.loads(z.read(name).decode("utf-8", "replace"))
    # The loop's channel (dd_weather.cpp LOOP_CHANNEL). A restored entry whose name no longer resolves saves as an
    # empty soundid: a looping channel still held on the player.
    return [s for s in level.get("sounds", []) if s.get("entchannel") == 77 or str(s.get("soundid", "")).startswith("ddsnd")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--data", required=True, help="play-data folder with ddruntime.pk3, overworld.pk3 and converter/")
    ap.add_argument("--out", required=True)
    ap.add_argument("--oldsave", help="load this save instead of rain.zds in step 2")
    ap.add_argument("--timeout", type=int, default=40)
    ap.add_argument("--soundslots", action="store_true", help="the compat_soundslots check instead of the save/load one")
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "cache"))
    load = "rain"
    if args.oldsave:
        shutil.copy(args.oldsave, os.path.join(out, "old.zds"))
        load = "old"
    extra = []
    with open(os.path.join(out, "ls.cfg"), "w") as f:
        if args.soundslots:
            f.write(f'wait 105; dd_sky "{DRY}"; wait 35; netevent ls_saw; wait 35; save body; wait 35; quit\n')
            harness = os.path.join(out, "ls_harness.pk3")
            with zipfile.ZipFile(harness, "w") as zf:
                zf.writestr("zscript.txt", HARNESS)
                zf.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "LSHarness" }\n')
            extra = [harness]
        else:
            f.write(f'wait 140; save rain; wait 35; dd_sky "{DRY}"; wait 35; load {load}; wait 105; save after; wait 35; quit\n')
    log = os.path.join(out, "log-log-ls-txt.txt")  # the engine renames +logfile log-ls.txt
    command = [sys.executable, QUIET, "--timeout", str(args.timeout), "--cwd", out, "--sound", "--", args.exe, "-iwad", IWAD, "-noautoload",
               "-config", os.path.join(out, "ls.ini"), "-savedir", out, "-nomonsters", "-skill", "3", "-stdout",
               "-file", os.path.join(args.data, "ddruntime.pk3"), os.path.join(args.data, "overworld.pk3"), *extra,
               "-ddtowncache", os.path.join(out, "cache"), "-ddconverter", os.path.join(args.data, "converter", "DungeonConverter.exe"),
               "-ddarena2", ARENA2, "+vid_fullscreen", "0", "+show_messages", "0", "+snd_mastervolume", "0", "+snd_musicvolume", "0",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+wipetype", "0",
               *(["+compat_soundslots", "1"] if args.soundslots else []), "+logfile", "log-ls.txt", "+dd_sky", RAIN, "+map", "DDOVER01", "+exec", "ls.cfg"]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=open(os.path.join(out, "ls.stdout"), "w"), stderr=subprocess.STDOUT)
    end, reason, text = time.time() + args.timeout + 5, "timeout", ""
    while time.time() < end:
        time.sleep(0.5)
        text = open(log, errors="replace").read() if os.path.exists(log) else ""
        if any(k in text for k in FATAL):
            reason = "fatal"
            break
        if proc.poll() is not None:
            reason = "exited"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print(f"run: {reason}")
    for line in text.splitlines():
        if line.startswith("DDWEATHER") or any(k in line for k in FATAL):
            print("  " + line[:200])
    if args.soundslots:
        path = os.path.join(out, "body.zds")
        if not os.path.exists(path):
            print("VERDICT: incomplete (body.zds missing)")
            return 2
        with zipfile.ZipFile(path) as z:
            level = json.loads(z.read(next(n for n in z.namelist() if n.endswith(".map.json"))).decode("utf-8", "replace"))
        saw = [(s.get("soundid"), s.get("entchannel")) for s in level.get("sounds", []) if s.get("soundid") == "weapons/sawidle"]
        print(f"body.zds saw entries: {saw}")
        print("VERDICT: " + ("PASS, the player's own looping sound survived with no loop wanted" if saw else
                             "FAIL, the player's own looping sound was stopped"))
        return 0 if saw else 1
    saved = loop_sounds(os.path.join(out, "rain.zds"))
    loaded = loop_sounds(os.path.join(out, load + ".zds"))
    after = loop_sounds(os.path.join(out, "after.zds"))
    print(f"rain.zds  loop entries: {saved}")
    if args.oldsave:
        print(f"old.zds   loop entries: {loaded}")
    print(f"after.zds loop entries: {after}")
    if after is None or saved is None:
        print("VERDICT: incomplete (a save is missing)")
        return 2
    stuck = bool(after)
    print("VERDICT: " + ("FAIL, the restored loop channel is still held with no loop wanted" if stuck else
                         "PASS, no rain loop after the load with no loop wanted") +
          ("; the loop is written into savegames" if saved else "; the loop is not written into savegames"))
    return 1 if stuck else 0


if __name__ == "__main__":
    sys.exit(main())
