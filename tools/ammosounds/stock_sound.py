import sys, zipfile
from pathlib import Path
sys.path.insert(0, r"D:\dev\DoomDaggerfall-loop\lane-ammosounds\worktree\tools\ammosounds")
import sound_test as T
exe, work = Path(sys.argv[1]), Path(sys.argv[2]); work.mkdir(parents=True, exist_ok=True)
h = work / "e1sound.pk3"
with zipfile.ZipFile(h, "w") as z:
    z.writestr("zscript.txt", T.HARNESS.replace("%GUNS%", '"RLShotgun", "RLPistol"'))
    z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "E1Sound" }\n')
lines = T.run(exe, [T.MODS / n for n in T.DRLA] + [h], work, sys.argv[3], [])
print("\n".join(l for l in lines if "E1SOUND playing" in l or "Opened device" in l or "Script error" in l))
