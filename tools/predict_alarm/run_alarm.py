"""The prediction alarm (UZDoom/src/dd_predict_alarm.cpp), with UZDoom alone on DOOM.WAD E1M1.

usage: run_alarm.py UZDOOM_EXE [OUT_FOLDER]
Three runs of about 12 s each, through quiet_run.py:
  quiet  -ddpredictalarm only: stock play must raise no alarm.
  drla   the same with play_drlax.bat's DRLA files.
  test   -ddpredictalarm -ddpredictalarmtest: the test makes the mistake on purpose (a spawn, a destroy, a player
         change while UZDoom predicts the player); the alarm must report all three, in the log only.
Prints PASS or FAIL for each check. Exit code 0 when every check passed.
"""
import re
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [str(MODS / n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]


def run(exe, out, name, flags):
    log = out / f"log-{name}.txt"  # UZDoom writes +logfile NAME to log-NAME.txt.
    log.unlink(missing_ok=True)
    cmd = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(out), "--", str(exe), "-noactivate", "-nosound", "-noautoload", "-iwad", IWAD,
           "-config", str(out / f"{name}.ini"), "-skill", "3", *flags, "+logfile", name, "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
           "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1", "+wait 420;quit"]
    subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    return log.read_text(errors="replace") if log.exists() else ""


def main():
    exe = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else exe.parent / "predict-alarm"
    out.mkdir(parents=True, exist_ok=True)
    ok = True

    def case(good, what):
        nonlocal ok
        ok &= bool(good)
        print("CASE", "pass" if good else "FAIL", what)

    quiet = run(exe, out, "quiet", ["-ddpredictalarm"])
    drla = run(exe, out, "drla", ["-ddpredictalarm", "-file", *DRLA])
    case("E1M1" in drla and "FATAL" not in drla, "the DRLA run (play_drlax.bat's files) reached E1M1")
    case("DDPREDICT ALARM" not in drla, "play with DRLA raised no alarm")
    test = run(exe, out, "test", ["-ddpredictalarm", "-ddpredictalarmtest"])
    for line in test.splitlines():
        if "DDPREDICT" in line:
            print(" ", line[:220])
    case("E1M1" in quiet and "FATAL" not in quiet, "the quiet run reached E1M1")
    case("DDPREDICT ALARM" not in quiet, "stock play raised no alarm")
    case("DDPREDICT TEST player cheats set" in test, "the test made its three changes while predicting")
    case(re.search(r"DDPREDICT ALARM spawn: Clip", test), "the alarm reported the spawn")
    case(re.search(r"DDPREDICT ALARM destroy: \w+", test) and "TEST destroy none" not in test, "the alarm reported the destroy")
    case(re.search(r"DDPREDICT ALARM player: cheats", test), "the alarm reported the player change")
    print("PREDICT ALARM", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
