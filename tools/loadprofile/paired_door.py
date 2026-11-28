"""The player's whole wait at a dungeon door, with both real games (work/notes/20261128-092351.md).

Usage: paired_door.py --kit KIT --converter EXE --out DIR GROUP
KIT is a staged play folder (uzdoom\\, dfu\\, data\\), such as review\\batch17-stage. EXE is a converter built with
Profile.cs (build_converters.py). Runs tools/runtime_dungeons/run_entries.py GROUP:runtime through quiet_run.py, with
DD_PROFILE set so the converter the engine starts logs its stages, and +developer 3 so UZDoom logs its node build.
Then prints the timeline from the bridge log, the console log, and the converter's stage marks.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRIES = HERE.parent / "runtime_dungeons" / "run_entries.py"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", type=Path, required=True)
    ap.add_argument("--converter", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--timeout", type=int, default=150)
    ap.add_argument("group")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    prof = args.out / "converter.prof"
    if prof.exists():
        prof.unlink()
    # The engine asks for the town before it knows the season, so it converts the summer copy at startup unless it is
    # cached (run_entries.py caches only the winter copy). Cache both, so the only conversion the run waits on is the door.
    cache = args.out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    summer = cache / f"T{int(args.group):05d}.ddt"
    if not summer.exists():
        subprocess.run([args.converter, "--group", args.group, "--ddt", str(summer), "--out", str(args.out / "work" / f"S{args.group}"),
                        "--arena2", r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"], check=True, capture_output=True)
    env = dict(os.environ, DD_PROFILE=str(prof))
    cmd = [sys.executable, str(ENTRIES), "--uzdoom", str(args.kit / "uzdoom" / "uzdoom.exe"), "--kit", str(args.kit), "--data", str(args.kit / "data"),
           "--converter", args.converter, "--out", str(args.out), "--timeout", str(args.timeout),
           "--uz-flag=+developer", "--uz-flag=3", f"{args.group}:runtime"]
    r = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL)
    run = args.out / f"run-{args.group}-runtime"
    console = (run / "log-console.txt").read_text(errors="replace") if (run / "log-console.txt").exists() else ""
    keys = ("DDTCONV", "BSP generation", "DFMesh", "DDHORIZON", "DDENC timing", "Textures precached", "script parsing")
    print("\nconsole timing lines:")
    for line in console.splitlines():
        if any(k in line for k in keys):
            print("  " + line.strip()[:200])
    for name in ("uz.log", "df.log"):
        p = run / name
        if not p.exists():
            continue
        print(f"\n{name} (seconds, bridge clock):")
        for line in p.read_text(errors="replace").splitlines():
            if re.search(r"door|dungeon|convert|arrival|loading|map change|setup|frozen|released|transition|load ", line, re.I):
                print("  " + line[:220])
    if prof.exists():
        print("\nconverter stages (pid stage wall_ms since_start_ms cpu_ms):")
        print(prof.read_text())
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
