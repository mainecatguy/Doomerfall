"""DOOM.WAD E1M1 with this worktree's Doomerfall packages and no bridge, stock and with the DRLA set, plus -norun.

usage: e1m1_check.py <uzdoom.exe> <scratch folder>
Prints each run's exit code, script errors and fatal lines; the gun enchantment code must stay silent without a bridge.
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = [str(MODS / n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Script error")

uz, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(out / "doomerfall.pk3")], stdout=subprocess.DEVNULL)
subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(out / "doomerfall-drla.pk3")], stdout=subprocess.DEVNULL)
for label, mods in (("stock", []), ("drla", DRLA)):
    files = mods + [str(out / "doomerfall.pk3")] + ([str(out / "doomerfall-drla.pk3")] if mods else [])
    log = out / f"log-check-{label}.txt"  # the engine names +logfile X as log-X.txt
    log.unlink(missing_ok=True)
    cmd = [sys.executable, QUIET, "--timeout", "40", "--cwd", str(out), "--", uz, "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(out / f"{label}.ini"),
           "-noautoload", "-skill", "3", "-file", *files, "+logfile", f"check-{label}", "+map", "E1M1", "+wait 105;quit",
           "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0"]
    code = subprocess.call(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    lines = log.read_text(errors="replace").splitlines() if log.exists() else []
    bad = [l for l in lines if any(k in l for k in FATAL) or "gunmagic" in l]
    print(label, "exit", code, "lines", len(lines), "E1M1", any("E1M1" in l for l in lines), "bad", len(bad))
    for l in bad[:10]:
        print("  ", l[:200])
code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(out), "--", uz, "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-stdout"],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("-norun exit", code)
