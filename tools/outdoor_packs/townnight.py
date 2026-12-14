"""Town night pack inside the town (outdoorpacks 05): gridpacks.py's realtown run (fast travel to Burgley, pixel 111,159,
real grid, 23:00 / 6:10 dawn / 23:00 next night) on current builds, in its own session folder.

  python townnight.py assemble   review\\outdoorpacks-townnight: Daggerfall Unity, launcher and pk3s from the
                                 review\\questbotb-session play folder (its data folder is linked, not copied), UZDoom
                                 from TN_BUILD (default: uzdoom-outdoorpacks04\\Release), doomerfall.pk3 from this worktree.
  python townnight.py run NAME   the realtown run; output as gridpacks.py prints it.
  python townnight.py check      DOOM.WAD E1M1 stock and with the DRLA set, and -norun.

Read the console log for the map (DDT07203 is Burgley's own map, DDOVER01 the countryside) and the DDENC lines.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SESSION = Path(r"D:\dev\DoomDaggerfall-loop\review\outdoorpacks-townnight")
PLAY = Path(r"D:\dev\DoomDaggerfall-loop\review\questbotb-session")
BUILD = Path(os.environ.get("TN_BUILD", r"D:\dev\DoomDaggerfall-build\uzdoom-outdoorpacks04\Release"))


def assemble():
    SESSION.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "dfu"):
        if (SESSION / name).exists():
            shutil.rmtree(SESSION / name)
    shutil.copytree(PLAY / "dfu", SESSION / "dfu", ignore=shutil.ignore_patterns("PortableAppdata"))
    shutil.copytree(PLAY / "uzdoom", SESSION / "uzdoom")
    for name in ("uzdoom.exe", "uzdoom.pk3"):
        shutil.copy2(BUILD / name, SESSION / "uzdoom" / name)
    if not (SESSION / "data").exists():
        subprocess.check_call(["cmd", "/c", "mklink", "/J", str(SESSION / "data"), str((PLAY / "data").resolve())])
    for name in ("doomerfall-launcher.exe", "dfitems.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(PLAY / name, SESSION / name)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(SESSION / "doomerfall.pk3")])
    print("assembled", SESSION)


os.environ["GP_REVIEW"] = str(SESSION)
if sys.argv[1:2] == ["assemble"]:
    assemble()
elif sys.argv[1:2] == ["run"]:
    name = sys.argv[2] if len(sys.argv) > 2 else "townnight"
    subprocess.call([sys.executable, str(HERE / "gridpacks.py"), "run", name, "realtown", "--dest", "111,159"])
else:
    subprocess.call([sys.executable, str(HERE / "gridpacks.py"), "check"])
