"""Doom alone on the overworld (DDOVER01) with an old-style DDWLDCFG that still asks for placeholder packs.

Usage: noplaceholder_solo.py EXE NAME [--timeout S]
Builds NAME.pk3 with tools/overworld/gen_overworld.py and the ow_harness.zs "pack" mode, then writes the old keys
(packchance 1.0, packsize 12, classes ZombieMan,ShotgunGuy,DoomImp,Demon) into its DDWLDCFG, as an overworld.pk3
installed before outdoorpacks 04 has them. The harness counts monsters on the first tic and drives east 36,864 units
(about 6 chunks), then prints OWRESULT with the living monsters. Before outdoorpacks 04 every chunk got 12 monsters;
now there should be none. Output in D:\\dev\\DoomDaggerfall-build\\overworld-tests\\log-NAME.txt.
"""
import argparse, os, subprocess, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OW = os.path.join(HERE, "..", "overworld")
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
WORK = r"D:\dev\DoomDaggerfall-build\overworld-tests"
FATAL = ("Fatal", "FATAL", "VM execution aborted", "Script error", "Execution could not continue")
OLD_KEYS = "packchance 1.0\npacksize 12\nclasses ZombieMan,ShotgunGuy,DoomImp,Demon\n"

ap = argparse.ArgumentParser()
ap.add_argument("exe")
ap.add_argument("name")
ap.add_argument("--timeout", type=int, default=45)
args = ap.parse_args()

os.makedirs(WORK, exist_ok=True)
fresh, pk3 = (os.path.join(WORK, args.name + e) for e in ("-gen.pk3", ".pk3"))
subprocess.check_call([sys.executable, os.path.join(OW, "gen_overworld.py"), "--out", fresh, "--start", "862,442", "--raw-world",
                       "--harness", os.path.join(OW, "ow_harness.zs"), "--mode", "pack"], stdout=subprocess.DEVNULL)
with zipfile.ZipFile(fresh) as src, zipfile.ZipFile(pk3, "w", zipfile.ZIP_DEFLATED) as dst:
    for item in src.infolist():
        data = src.read(item.filename)
        if item.filename == "DDWLDCFG":
            data = data.decode() + OLD_KEYS
            print("DDWLDCFG:", data.replace("\n", " | "))
        dst.writestr(item, data)
os.remove(fresh)

log = os.path.join(WORK, "log-" + args.name + ".txt")
if os.path.exists(log):
    os.remove(log)
game = [args.exe, "-iwad", IWAD, "-file", pk3, "-config", os.path.join(WORK, args.name + ".ini"), "-nosound", "-noautoload",
        "-skill", "3", "-width", "640", "-height", "360", "+logfile", args.name, "+vid_fullscreen", "0", "+wipetype", "0",
        "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "DDOVER01"]
proc = subprocess.Popen([sys.executable, QUIET, "--timeout", str(args.timeout), "--cwd", WORK, "--"] + game,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
reason, end = "timeout", time.time() + args.timeout + 5
while time.time() < end and proc.poll() is None:
    time.sleep(0.5)
    text = open(log, errors="replace").read() if os.path.exists(log) else ""
    if "OWDONE" in text:
        reason = "OWDONE"
        break
    if any(k in text for k in FATAL):
        reason = "fatal"
        break
if proc.poll() is None:
    subprocess.call(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    proc.wait()
print("stopped:", reason)
for line in (open(log, errors="replace") if os.path.exists(log) else []):
    if any(k in line for k in ("DDTM active", "DDTM place", "OWPACK", "OWRESULT", "DDMON spawner", "Script error", "Fatal", "FATAL", "aborted")):
        print(line.rstrip()[:240])
