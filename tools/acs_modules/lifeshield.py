"""Schism's Lifeshield Sphere in Doom alone, to show its ACS library (Acs/LFSHITEM) runs.

usage: lifeshield.py <uzdoom.exe> <patched mods folder> <run name>
Loads DOOM2 MAP01 with the patched Walpurgis and Schism copies and the DRLA set, and lifeshield.zs, which gives 100
armor and a sphere, uses it, and logs what happens. Starts UZDoom through quiet_run.py itself.
PASS when the sphere is used, the power starts, blocks 40 damage, drains armor, and ends when the armor runs out.
Logs go to <patched mods folder>/../acs-modules/lifeshield-<run name>.txt.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [MODS / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]


def main():
    exe, patched, name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    out = patched.parent / "acs-modules"
    out.mkdir(exist_ok=True)
    harness = out / "ls-harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "lifeshield.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "LSHarness" }\n')
    log = out / f"log-lifeshield-{name}.txt"
    log.unlink(missing_ok=True)
    files = [patched / n for n in ("walpurgis-dfc.pk3", "schism-dfc.pk3", "schism-patch-dfc.pk3")] + DRLA + [harness]
    game = [exe, "-iwad", IWAD, "-file", *map(str, files), "-config", str(out / "lifeshield.ini"), "-nosound", "-noautoload",
            "-nomonsters", "-skill", "3", "+logfile", f"lifeshield-{name}", "+vid_fullscreen", "0", "+wipetype", "0",
            "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "MAP01"]
    proc = subprocess.Popen([sys.executable, QUIET, "--cwd", str(out), "--timeout", "90", "--", *game],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 95
    text = ""
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        text = log.read_text(errors="replace") if log.exists() else ""
        if "LSDONE" in text or "DIED WITH FATAL" in text:
            time.sleep(0.5)
            break
    if proc.poll() is None:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    text = log.read_text(errors="replace") if log.exists() else ""
    for l in text.splitlines():
        if l.startswith("LS") or "invalid acs module" in l.lower() or "not enough armor" in l:
            print(l)
    use = re.search(r"LSUSE used (\d) powered (\d)", text)
    drain = re.search(r"LSDRAIN armor (\d+) -> (\d+) in 60 tics; damage 40 took health (\d+) -> (\d+)", text)
    end_ = re.search(r"LSEND power ended at tic (\d+) with armor (\d+)", text)
    ok = bool(use and use.groups() == ("1", "1") and drain and int(drain[2]) < int(drain[1]) and drain[3] == drain[4] and end_
              and int(end_[2]) == 0 and "invalid acs module" not in text.lower())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
