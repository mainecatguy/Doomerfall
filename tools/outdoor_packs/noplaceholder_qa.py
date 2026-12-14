"""Paired QA session for outdoorpacks 04 (no placeholder packs): walkback_qa.py with a chosen UZDoom build.

  set NP_BUILD=<folder with uzdoom.exe and uzdoom.pk3>   (default: this lane's build, uzdoom-outdoorpacks04\\Release)
  set NP_SESSION=<review session folder>                 (default: review\\outdoorpacks-noplaceholder)
  python noplaceholder_qa.py assemble | start | <any qa.py command>

The play folder is review\\questbotb-session, whose data\\overworld.pk3 is an installed one that still lists the old
DDWLDCFG packchance/packsize/classes. Daggerfall gets -dfgridpacktest wild (one test grid pack outdoors). The
walkback.zs harness adds `netevent wb` (every monster, living or dead). Placeholder pack monsters carry ids that start
with 4 (bit 62 alone): grep the console log for "DDMON spawner ... gave 4" and for "DDENC outdoor grid".
"""
import os, runpy, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
R = r"D:\dev\DoomDaggerfall-loop\review"
SESSION = os.environ.get("NP_SESSION", R + r"\outdoorpacks-noplaceholder")
os.environ.update(DDQA_SESSION=SESSION, DDQA_PLAY=R + r"\questbotb-session",
                  DDQA_BUILD=os.environ.get("NP_BUILD", r"D:\dev\DoomDaggerfall-build\uzdoom-outdoorpacks04\Release"),
                  DDQA_SECONDS="900", DDQA_DFU_ARGS="-dfgridpacktest wild")
os.makedirs(SESSION, exist_ok=True)
H = os.path.join(SESSION, "walkback_harness.pk3")
with zipfile.ZipFile(H, "w") as z:
    z.writestr("zscript.txt", open(os.path.join(HERE, "walkback.zs")).read())
    z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "WBHarness" }\n')
real = subprocess.Popen.__init__
def patched(self, cmd, *a, **k):
    if isinstance(cmd, list) and "--mod" in cmd:
        cmd = cmd + ["--mod", H]
    real(self, cmd, *a, **k)
subprocess.Popen.__init__ = patched
sys.argv = [os.path.join(HERE, "..", "qa", "qa.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
