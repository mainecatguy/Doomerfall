import os, runpy, subprocess, sys, zipfile
R = r"D:\dev\DoomDaggerfall-loop\review"
SESSION = R + r"\outdoorpacks-walkback"
os.environ.update(DDQA_SESSION=SESSION, DDQA_PLAY=R + r"\questbotb-session", DDQA_BUILD=R + r"\questbotb-session\uzdoom",
                  DDQA_SECONDS="2400", DDQA_DFU_ARGS="-dfgridpacktest wild")
os.makedirs(SESSION, exist_ok=True)
H = SESSION + r"\walkback_harness.pk3"
with zipfile.ZipFile(H, "w") as z:
    z.writestr("zscript.txt", open(r"D:\dev\DoomDaggerfall-loop\lane-outdoorpacks\worktree\tools\outdoor_packs\walkback.zs").read())
    z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "WBHarness" }\n')
real = subprocess.Popen.__init__
def patched(self, cmd, *a, **k):
    if isinstance(cmd, list) and "--mod" in cmd:
        cmd = cmd + ["--mod", H]
    real(self, cmd, *a, **k)
subprocess.Popen.__init__ = patched
sys.argv = [r"D:\dev\DoomDaggerfall-loop\lane-outdoorpacks\worktree\tools\qa\qa.py"] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
