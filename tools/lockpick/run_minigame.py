"""Doom-only test of the lockpicking minigame (mods/doomerfall DoomerfallLockpick.zs).

Runs E1M1 with the Doomerfall mod and tools/lockpick/harness through quiet_run, with or without the DRLA set, and
prints the harness's LPTEST lines. Exit 0 only when every case passed.

    python tools/lockpick/run_minigame.py --out <dir> [--drla] [--exe uzdoom.exe] [--sounds]

--sounds runs with the sound system on (at master volume 0, so nothing is heard) and Daggerfall's data (-ddarena2),
and also checks the minigame's sounds in the log, in order: case 0 two target hits and the lock opening, case 1 two misses
that each use a retry (the break sound too, owner 2026-12-12), a pick breaking with a pick left and then the lock opening, case 2 the last pick breaking. Each must be logged as started.
"""
import argparse, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
SOUNDS = {"hit": "clip_360", "open": "clip_316", "retry": "doomerfall/lockpick/break",
          "break": "doomerfall/lockpick/break"}
WANT = ["hit", "hit", "open", "retry", "retry", "break", "open", "break"]  # cases 0, 1 and 2
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--drla", action="store_true")
    ap.add_argument("--exe", default=r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe")
    ap.add_argument("--timeout", type=int, default=35)
    ap.add_argument("--sounds", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    name = "drla" if a.drla else "stock"
    log = os.path.join(a.out, "lp-%s.log" % name)
    files = [os.path.join(MODS, f) for f in DRLA] if a.drla else []
    files += [os.path.join(ROOT, "mods", "doomerfall", "src"), os.path.join(ROOT, "tools", "lockpick", "harness")]
    cmd = [sys.executable, QUIET, "--timeout", str(a.timeout)] + (["--sound"] if a.sounds else []) + ["--", a.exe, "-iwad", IWAD, "-file"] + files + [
        "-config", os.path.join(a.out, "lp-%s.ini" % name), "-skill", "3", "+map", "E1M1", "+vid_fullscreen", "0",
        "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    if a.sounds:
        cmd += ["-ddarena2", ARENA2, "+snd_mastervolume", "0"]
    cmd.append("-stdout")
    with open(log, "w", encoding="utf-8") as f:
        subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT)
    text = open(log, encoding="utf-8", errors="replace").read()
    for line in text.splitlines():
        if re.search(r"LPTEST|DFLOCKPICK|Script error|ZScript|error", line):
            print(line)
    m = re.search(r"LPTEST done (\d+)/(\d+)", text)
    ok = bool(m) and m.group(1) == m.group(2) == "10"  # nine cases and the menu check
    if a.sounds:
        sounds = re.findall(r"DFLOCKPICK sound (\w+) (\S+) (started|not playing)", text)
        got = [s[0] for s in sounds][:len(WANT)]
        bad = [s for s in sounds[:len(WANT)] if s[1] != SOUNDS.get(s[0]) or s[2] != "started"]
        # The last of them must come right before case 2's end, the last pick breaking (token 102, result miss).
        last = re.search(r"DFLOCKPICK sound break \S+ started\s*\n\s*DFLOCKPICK miss token 102", text)
        # A miss with a retry left (case 1, twice) plays the break sound too, logged right before its miss line.
        retry = len(re.findall(r"DFLOCKPICK sound retry doomerfall/lockpick/break started\s*\n\s*"
                               r"DFLOCKPICK miss token 101 \(pointer [\d.]+\), retries left [10]", text))
        sok = got == WANT and not bad and bool(last) and retry == 2
        print("SOUNDS", got, "bad", bad, "last pick", bool(last), "retry misses", retry, "PASS" if sok else "FAIL")
        ok = ok and sok
    if not ok:
        print(chr(10).join(text.splitlines()[-15:]))
    print("RESULT", name, "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
