"""Extraction Playtest dungeon start: does stock DOOM.WAD E1M1 still load and run with the Doomerfall mod and the flag on,
alone and with the DRLA set from play_drlax.bat? The start handler must stay idle there (no DDEXTRACT line).

Usage: python e1m1_check.py --out <dir outside the repo> [--uzdoom <exe>]
"""
import argparse
import os
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", "..", "mods", "doomerfall", "src"))
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
DRLA = [os.path.join(MODS, n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--uzdoom", default=r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe")
    parser.add_argument("--baseline", action="store_true", help="leave the mod out, to see what the engine and DRLA give alone")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    ok = True
    check = os.path.join(args.out, "e1check.pk3")
    with zipfile.ZipFile(check, "w") as z:
        z.write(os.path.join(HERE, "e1_zscript.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'GameInfo\n{\n\tAddEventHandlers = "DDE1Check"\n}\n')
    for name, extra in (("stock", []), ("drla", DRLA)):
        if args.baseline:
            name += "-base"
        config = os.path.join(args.out, f"{name}.ini")
        with open(config, "w", newline="\n") as f:
            f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\n")
        log = os.path.join(args.out, f"log-e1{name}.txt")
        if os.path.exists(log):
            os.remove(log)
        with open(os.path.join(args.out, f"console-{name}.txt"), "w") as console:
            process = subprocess.Popen([sys.executable, QUIET, "--timeout", "40", "--cwd", args.out, "--", args.uzdoom, "-iwad", IWAD,
                                        "-file", *extra, *([] if args.baseline else [MOD]), check, "-config", config, "-skill", "3",
                                        "-stdout", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
                                        "+set", "dd_extraction_playtest", "1", "+logfile", "e1" + name, "+map", "E1M1"],
                                       stdout=console, stderr=subprocess.STDOUT)
            began = time.time()
            while process.poll() is None and time.time() - began < 45:
                time.sleep(0.5)
                if os.path.exists(log) and "DDE1CHECK DONE" in open(log, errors="replace").read():
                    break
            if process.poll() is None:  # our own run, by its process id
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
                process.wait()
        text = open(log, errors="replace").read() if os.path.exists(log) else ""
        # DRLA's own MENUDEF and translation errors show without the mod too (--baseline); only ours, or a stop, fail.
        errors = [l for l in text.splitlines() if ("Script error" in l and "doomerfall" in l.lower()) or "could not continue" in l
                  or "VM execution aborted" in l]
        started = "DDE1CHECK running E1M1" in text
        idle = "DDEXTRACT" not in text
        good = started and idle and not errors
        ok &= good
        print(f"{'PASS' if good else 'FAIL'} {name}: map started {started}, start handler idle {idle}, errors {errors[:2] or 'none'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
