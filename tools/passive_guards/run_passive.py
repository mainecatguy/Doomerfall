"""Paired passive guard test: enters a town's dungeon door (a castle) with both real games on a private desktop, holds
the arrival for about 35 s while tools/passive_guards/harness.zs watches, provokes and kills passive guard bots.

Usage: run_passive.py --scenario hurt|steal|door|quest|monster --uzdoom EXE --kit DIR --data DIR --converter EXE
       --out DIR GROUP [--mod PK3 ...]   (quest also needs --dfu-flag=-dfhostiletest --dfu-flag=15)
It reuses tools/runtime_dungeons/run_entries.py (door press, conversion, launcher) in its "shot" mode with a longer
hold, plus the harness. Prints the PG lines, Daggerfall's "passive guards:" lines and Doom's DDGUARD/DDENC passive lines.
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRIES = HERE.parent / "runtime_dungeons" / "run_entries.py"


def main():
    args = sys.argv[1:]
    at = args.index("--scenario")
    scenario = args[at + 1]
    del args[at:at + 2]
    out = Path(args[args.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    harness = out / "pg_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", 'version "4.10"\n' + (HERE / "harness.zs").read_text().replace("@SCENARIO@", scenario))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "PGHarness" }\n')
    text = ENTRIES.read_text()
    # The door harness keeps the player in god mode; harness.zs suspends it (PGNoGod) while the provoked guards shoot.
    text = text.replace('text.replace("@MODE@", "route")', 'text.replace("@MODE@", "shot").replace("st.timer > 330", "st.timer > 1300")'
                        r""".replace("players[0].cheats |= CF_GODMODE;", "if (!p.FindInventory(\"PGNoGod\")) players[0].cheats |= CF_GODMODE;")""")
    text = text.replace('HARNESS = Path(__file__).resolve().parents[1] / "overworld" / "door_harness.zs"',
                        f'HARNESS = Path(r"{HERE.parent / "overworld" / "door_harness.zs"}")')
    script = out / "run_entries_passive.py"
    script.write_text(text)
    code = subprocess.call([sys.executable, str(script), "--timeout", "150", "--mod", str(harness),
                            "--uz-flag=+dd_debugmessages", "--uz-flag=1"] + args)	# DDGUARD lines in the console log
    for run in sorted(out.glob("run-*")):
        con = run / "log-console.txt"
        uz = run / "uz.log"
        df = run / "df.log"
        for path, keys in ((con, ("PG", "DTARRIVE", "DTDONE")), (uz, ("DDGUARD", "passive")), (df, ("passive guards:", "hostiletest:", "hud:", "talk:", "Daggerfall is in dungeon"))):
            if not path.exists():
                print(f"   no {path.name}")
                continue
            for line in path.read_text(errors="replace").splitlines():
                if any(k in line for k in keys):
                    print(f"   {path.name}: {line[:220]}")
    return code


if __name__ == "__main__":
    sys.exit(main())
