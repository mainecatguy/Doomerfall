"""Screenshots of the lockpick target pop on consecutive tics (tools/lockpick/anim), with the Doomerfall mod on E1M1.

    python -I tools/lockpick/anim_shots.py --exe <uzdoom.exe> --out <dir>

Writes <dir>/shots/*.png (one per tic: one before the first hit, then 15 from the tic each of the two targets turns
green) and <dir>/log-anim.txt, and prints the LPANIM lines. Exit 0 when all 31 shots were captured.
"""
import argparse, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    shots = os.path.join(out, "shots")
    shutil.rmtree(shots, ignore_errors=True)
    os.makedirs(shots)
    log = os.path.join(out, "log-anim.txt")  # UZDoom's +logfile writes log-<name>.txt in the working folder
    if os.path.exists(log):
        os.remove(log)
    cmd = [sys.executable, QUIET, "--timeout", "25", "--cwd", out, "--", a.exe, "-iwad", IWAD, "-file",
           os.path.join(ROOT, "mods", "doomerfall", "src"), os.path.join(ROOT, "tools", "lockpick", "anim"),
           "-config", os.path.join(out, "anim.ini"), "-skill", "3", "-nomonsters", "+map", "E1M1", "+logfile", "anim",
           "+cl_capfps", "1", "+enablescriptscreenshot", "1", "+screenshot_type", "png", "+screenshot_dir", shots,
           "+vid_scalemode", "5", "+vid_scale_customwidth", "960", "+vid_scale_customheight", "540",
           "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    text = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else ""
    for line in text.splitlines():
        if re.search(r"LPANIM|DFLOCKPICK|Script error|ZScript", line):
            print(line)
    n = len([f for f in os.listdir(shots) if f.endswith(".png")])
    print("SHOTS", n, "in", shots)
    return 0 if n == 31 else 1


if __name__ == "__main__":
    sys.exit(main())
