"""E1M1 checks for the netcommand fix, stock and with DRLA: startup (-norun, exit 1337), then a played E1M1 that
autosaves at maptime 70 (a probe event handler), then a new launch that loads that save and plays on for 3 s.

usage: e1m1_check.py <uzdoom.exe> <run dir>      (the run folder is deleted and recreated)"""
import glob, os, shutil, subprocess, sys, time, zipfile
EXE, RUN = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
DRLA = [os.path.join(MODS, n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
BG = ["+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
FATAL = ("Unknown net command", "VM execution aborted", "Execution could not continue", "FATAL")
PROBE = """
class NetTestProbe : EventHandler
{
	override void WorldTick()
	{
		if (level.maptime == 70) { level.MakeAutoSave(); Console.Printf("NETTEST saved at maptime %d", level.maptime); }
		if (level.maptime > 0 && level.maptime %% 35 == 0) Console.Printf("NETTEST tick maptime %d time %d", level.maptime, level.time);
	}
}
""".replace("%%", "%")


def make_probe():
    pk3 = os.path.join(RUN, "probe.pk3")
    with zipfile.ZipFile(pk3, "w") as z:
        z.writestr("zscript/probe.zs", PROBE)
        z.writestr("ZSCRIPT.txt", 'version "4.14"\n#include "zscript/probe.zs"\n')
        z.writestr("MAPINFO.txt", 'gameinfo { AddEventHandlers = "NetTestProbe" }\n')
    return pk3


def run(name, args, secs, until=None):
    log = os.path.join(RUN, "log-" + name + ".txt")  # this build writes +logfile X to log-X.txt in the working folder
    cmd = [sys.executable, QUIET, "--timeout", str(secs + 10), "--cwd", RUN, "--", EXE, "-iwad", IWAD, "-noautoload", "-skill", "3",
           "-config", os.path.join(RUN, name + ".ini"), "-savedir", os.path.join(RUN, "saves"), "-nosound", "+logfile", name] + BG + args
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end, body = time.time() + secs, ""
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        body = open(log, errors="replace").read() if os.path.exists(log) else ""
        if any(k in body for k in FATAL) or (until and until in body):
            time.sleep(0.5)
            break
    rc = proc.poll()
    if rc is None:
        subprocess.run(["taskkill", "/f", "/t", "/pid", str(proc.pid)], capture_output=True)
        proc.wait()
    body = open(log, errors="replace").read() if os.path.exists(log) else ""
    return rc, body


shutil.rmtree(RUN, ignore_errors=True)
os.makedirs(os.path.join(RUN, "saves"))
probe = make_probe()
results, ok = [], True
for name, mods in (("stock", []), ("drla", DRLA)):
    files = ["-file"] + mods if mods else []
    rc, _ = run(name + "-norun", files + ["-norun"], 60)
    good = rc == 1337
    ok &= good
    results.append(f"{name} startup: exit {rc} ({'PASS' if good else 'FAIL'})")
    for old in glob.glob(os.path.join(RUN, "saves", "*")):
        os.remove(old)
    rc, body = run(name + "-save", ["-file"] + mods + [probe, "-warp", "1", "1"], 30, until="NETTEST tick maptime 140")
    saves = glob.glob(os.path.join(RUN, "saves", "*.zds"))
    good = "NETTEST saved at maptime 70" in body and "NETTEST tick maptime 140" in body and bool(saves) and not any(k in body for k in FATAL)
    ok &= good
    results.append(f"{name} E1M1 play+save: saves {len(saves)}, fatal {[k for k in FATAL if k in body]} ({'PASS' if good else 'FAIL'})")
    if saves:
        rc, body = run(name + "-load", ["-file"] + mods + [probe, "-loadgame", os.path.basename(saves[0])], 30, until="NETTEST tick maptime 175")
        ticks = [l for l in body.splitlines() if l.startswith("NETTEST tick")]
        good = "NETTEST tick maptime 175" in body and not any(k in body for k in FATAL)
        ok &= good
        results.append(f"{name} E1M1 load+play: first {ticks[:1]}, last {ticks[-1:]}, fatal {[k for k in FATAL if k in body]} ({'PASS' if good else 'FAIL'})")
print("\n".join(results))
print("E1M1 CHECKS PASS" if ok else "E1M1 CHECKS FAIL")
