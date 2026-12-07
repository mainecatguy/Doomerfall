"""Stock-map check for Doomerfall's footsteps (UZDoom/src/playsim/dd_footsteps.cpp): DOOM.WAD E1M1, stock and with the
DRLA set from play_drlax.bat, each on a private desktop for about 20 s with a probe that walks the player forward.
Passes when both start E1M1, show no fatal or script error, and no footstep plays (no DDSTEP line with
+dd_footstep_log 1): footsteps exist only in Daggerfall's places.

usage: e1m1_check.py <uzdoom.exe> <run dir>"""
import os, shutil, subprocess, sys, zipfile

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
DRLA = [os.path.join(MODS, m) for m in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
PROBE = '''version "4.14"
class FSE1Walk : EventHandler
{
	override void WorldTick()
	{
		let mo = players[consoleplayer].mo;
		if (!mo || level.maptime < 35) return;
		if (level.maptime < 35 * 12) { mo.angle += 2; mo.vel.xy = Actor.AngleToVector(mo.angle, 8); }
		if (level.maptime == 35 * 12) Console.Printf("FSE1 walked map=%s", level.MapName);
	}
}
'''


def main():
    exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    shutil.rmtree(out, ignore_errors=True)
    fails = []
    for name, files in (("stock", []), ("drla", DRLA)):
        run = os.path.join(out, name)
        os.makedirs(run)
        pk3 = os.path.join(run, "walk.pk3")
        with zipfile.ZipFile(pk3, "w") as z:
            z.writestr("zscript.txt", PROBE)
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FSE1Walk" }\n')
        cmd = [sys.executable, QUIET, "--timeout", "45", "--cwd", run, "--", exe, "-iwad", IWAD, "-file", *files, pk3,
               "-config", os.path.join(run, "uz.ini"), "-skill", "3", "+map", "E1M1", "+logfile", "log.txt", "+dd_footstep_log", "1",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
        subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # quiet_run renames the +logfile file (log.txt -> log-log-txt.txt).
        log = "".join(open(os.path.join(run, f), errors="replace").read() for f in os.listdir(run) if f.startswith("log") and f.endswith(".txt"))
        # DRLA's own lumps give three non-fatal parse errors on every UZDoom build (also the uzdoom-mesh build of
        # play_drlax.bat, before this change): its TRNSLATE and two MENUDEF lumps.
        known = ('"translation" line 1:', "menudef.monster\" line 21:", "menudef.skillmenu\" line 11:")
        bad = [l for l in log.splitlines() if any(k in l for k in ("FATAL", "Script error", "VM execution aborted", "DDSTEP"))
               and not any(k in l for k in known)]
        walked = "FSE1 walked map=E1M1" in log
        print(f"{name}: walked {walked}, bad lines {len(bad)}")
        for l in bad[:5]:
            print("   ", l)
        if not walked or bad:
            fails.append(name)
    print("E1M1 CHECK", "PASS" if not fails else "FAIL " + ", ".join(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
