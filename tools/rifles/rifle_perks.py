"""Paired check of the Rifles perks (mods/doomerfall/src/zscript/DoomerfallRifles.zs).

usage: python tools/rifles/rifle_perks.py <play folder> <work folder> [--travel]

--travel runs rifle_travel.zs instead: both bonus pools must still work after a map change (E1M1 to E1M2). The script
then also fails unless the harness reports PASS.

<play folder> is a paired play folder (doomerfall-launcher.exe, uzdoom/, dfu/). It is copied once to <work folder>/play,
and doomerfall.pk3 there is built from this worktree. One launch through the launcher and quiet_run.py: UZDoom on
DOOM.WAD E1M1 with play_drlax.bat's DRLA set and rifle_perks.zs; Daggerfall Unity with -dfsynctest. The output is
<work folder>/play/run/log-perks.txt (log-travel.txt with --travel): the harness's RIFLET lines and the perks' own "rifles:" lines.
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
SECONDS = 360
# drlax 1.2b prints its own 'Script error, "translation"' at startup; only ours and fatal ones stop the run.
BAD = re.compile(r'Script error, "(doomerfall|rifle-perks)\.pk3|(doomerfall|rifle-perks)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted|Execution could not continue', re.I)


def main():
    travel = "--travel" in sys.argv
    if travel:
        sys.argv.remove("--travel")
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source_file, handler = ("rifle_travel.zs", "RifleTravel") if travel else ("rifle_perks.zs", "RiflePerks")
    source, work = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    play = work / "play"
    if not play.exists():
        shutil.copytree(source, play, ignore=shutil.ignore_patterns("run", "Saves"))
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(play / "doomerfall.pk3")], check=True)
    harness = work / "rifle-perks.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(Path(__file__).with_name(source_file), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "%s" }\n' % handler)

    run = play / "run"
    run.mkdir(exist_ok=True)
    log_name = "travel" if travel else "perks"
    con = run / f"log-{log_name}.txt"
    con.unlink(missing_ok=True)
    uz = ["-noactivate", "-config", str(run / "perks.ini"), "-savedir", str(run / "saves"), "+logfile", log_name, "-nosound",
          "-noautoload", "-skill", "3", "-nomonsters", "+map", "E1M1", "+vid_fullscreen", "0", "+set", "dd_ruletest", "1",
          "+set", "dd_perklog", "1", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    df = ["-dfsynctest", DAGGER, "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", str(SECONDS), "--", str(play / "doomerfall-launcher.exe"), "--minimized",
               "--uzdoom", str(play / "uzdoom" / "uzdoom.exe"), "--dfu", str(play / "dfu" / "DaggerfallUnity.exe"), "--iwad", IWAD,
               "--uzdoom-cwd", str(run), "--log", str(run / "perks-launcher.log")]
    for mod in [MODS / f for f in DRLA] + [play / "doomerfall.pk3", harness]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + SECONDS
    text = ""
    while time.time() < end and proc.poll() is None:
        time.sleep(1)
        text = con.read_text(encoding="utf-8", errors="replace") if con.exists() else ""
        if "RIFLET done" in text or BAD.search(text):
            break
    if proc.poll() is None:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)  # our own run only
    errors = [l for l in text.splitlines() if BAD.search(l)]
    print("errors:", errors[:5])
    print("done" if "RIFLET done" in text else "NOT FINISHED", con)
    for line in text.splitlines():
        if "RIFLET travel" in line:
            print(line)
    passed = not travel or "RIFLET travel result PASS" in text
    sys.exit(0 if "RIFLET done" in text and not errors and passed else 1)


if __name__ == "__main__":
    main()
